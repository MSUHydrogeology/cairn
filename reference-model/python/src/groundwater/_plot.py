# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Head-profile plotting and the finite-interval exact reference."""

from math import exp, pi, sin
from xml.etree import ElementTree


def _exact(x, length, time, diffusivity, left, right):
    u = x / length
    tau = diffusivity * time / length**2
    departure = sum(
        2 * sin(k * pi * u) * exp(-(k * pi)**2 * tau) / (k * pi)
        for k in range(1, 17)
    )
    return right + (left - right) * (1 - u - departure)


def _profiles(case, result):
    length, dt = case["length_m"], case["dt_day"]
    left, right = case["left"], case["right"]
    diffusivity = case["thickness_m"] * case["k_left_m_day"] / case["storativity"]
    reference = (
        left["kind"] == right["kind"] == "head"
        and right["value"] == case["initial_head_m"]
        and case["k_left_m_day"] == case["k_right_m_day"]
        and case["recharge_m_day"] == case["well"]["extraction_m2_day"] == 0
    )
    for step, heads in zip(result.steps.tolist(), result.heads.tolist(), strict=True):
        if step == 0:
            continue
        time = step * dt
        yield step, time, "Model", result.x_m.tolist(), heads
        if reference and diffusivity * time / length**2 >= 0.025:
            xs = (0.0, *result.x_m.tolist(), float(length))
            exact = tuple(_exact(x, length, time, diffusivity, left["value"], right["value"])
                          for x in xs)
            yield step, time, "Exact", xs, exact


def write_svg(case, result, destination):
    """Write the positive-time model profiles to an SVG file.

    Promises:
    - Label distance, head and time in the case units and give the demo's
      finite-interval exact curves distinguishable labeled overlays.
    """
    profiles = list(_profiles(case, result))
    if not profiles:
        raise ValueError("the plot needs at least one positive output step")
    low = min(min(heads) for _, _, _, _, heads in profiles)
    high = max(max(heads) for _, _, _, _, heads in profiles)
    pad = 0.05 * (high - low or max(abs(high), 1))
    low, high = low - pad, high + pad
    length = case["length_m"]
    left, top, width, height = 82, 42, 526, 300
    bottom = top + height
    legend = bottom + 84
    svg = ElementTree.Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg",
        "viewBox": f"0 0 650 {legend + 24 * len(profiles)}",
        "font-family": "sans-serif",
        "font-size": "13",
        "role": "img",
        "aria-label": "Groundwater head profiles",
    })

    def line(x0, y0, x1, y1, color="#334155"):
        ElementTree.SubElement(svg, "line", x1=str(x0), y1=str(y0), x2=str(x1), y2=str(y1),
                               stroke=color)

    def text(x, y, label, **attrs):
        ElementTree.SubElement(svg, "text", x=str(x), y=str(y), **attrs).text = label

    def screen_x(x):
        return left + width * x / length

    def screen_y(head):
        return top + height * (high - head) / (high - low)

    ElementTree.SubElement(svg, "title").text = f"Groundwater head profiles, {case['id']}"
    ElementTree.SubElement(svg, "rect", width="100%", height="100%", fill="white")
    for index in range(5):
        x = screen_x(length * index / 4)
        value = low + (high - low) * index / 4
        y = screen_y(value)
        line(left, y, left + width, y, "#e2e8f0")
        text(left - 9, y + 4, f"{value:.3g}", **{"text-anchor": "end"})
        text(x, bottom + 19, f"{length * index / 4:.3g}", **{"text-anchor": "middle"})
    line(left, top, left, bottom)
    line(left, bottom, left + width, bottom)
    text(345, bottom + 44, "Distance (m)", **{"text-anchor": "middle"})
    text(24, 192, "Head (m)", transform="rotate(-90 24 192)", **{"text-anchor": "middle"})
    text(left, legend - 20, "Time (days)", **{"font-weight": "bold"})

    palette = ("#1251a0", "#a84515", "#137354", "#7e3987", "#57530d")
    time_colors = {}
    for index, (step, time, kind, xs, heads) in enumerate(profiles):
        color = time_colors.setdefault(step, palette[len(time_colors) % len(palette)])
        label = f"{kind}, {time:g} days"
        y = legend + 23 * index
        points = " ".join(f"{screen_x(x):.12g},{screen_y(h):.12g}"
                          for x, h in zip(xs, heads, strict=True))
        attrs = {
            "fill": "none",
            "stroke": color,
            "stroke-width": "2",
            "data-kind": kind.lower(),
            "data-step": str(step),
            "data-time-day": repr(time),
            "data-x-m": " ".join(map(repr, xs)),
            "data-head-m": " ".join(map(repr, heads)),
        }
        if kind == "Exact":
            attrs["stroke-dasharray"] = "6 4"
        curve = ElementTree.SubElement(svg, "polyline", points=points, **attrs)
        ElementTree.SubElement(curve, "title").text = label
        line(left, y - 4, left + 26, y - 4, color)
        if kind == "Exact":
            svg[-1].set("stroke-dasharray", "6 4")
        text(left + 36, y, label)
    ElementTree.ElementTree(svg).write(destination, encoding="utf-8", xml_declaration=True)
