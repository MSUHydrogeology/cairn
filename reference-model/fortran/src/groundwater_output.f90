! SPDX-License-Identifier: MIT
! Copyright (c) 2026 Anthony Kendall and the Cairn contributors
! Promises:
! - text gives the shortest text that reads back as the same binary64 number (a whole number has no point).
! - write_tables writes the SPEC.md CSV tables at binary64 round-trip precision, and write_svg writes the
!   positive-time profiles with labeled exact overlays.
! - execute runs the public run or plot command on a case file and writes nothing when the case is refused.
module groundwater_output
  use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
  use case_json
  use groundwater
  implicit none
  private
  real(dp), parameter :: pi = 3.14159265358979323846_dp
  public :: text, itoa, write_tables, write_svg, execute
contains
  subroutine execute(command, case_path, destination, status, message)
    character(*), intent(in) :: command, case_path, destination
    integer, intent(out) :: status
    character(:), allocatable, intent(inout) :: message
    type(cj_case) :: model
    type(solution_t) :: sol
    status = GW_IO
    if (.not. load_case_file(case_path, '', 0, model, message)) return
    call solve(model, sol, status, message)
    if (status /= GW_OK) return
    if (command == 'run') then
      call write_tables(model, sol, destination, status, message)
    else
      call write_svg(model, sol, destination, status, message)
    end if
  end subroutine

  function itoa(value) result(out)
    integer(8), intent(in) :: value
    character(:), allocatable :: out
    character(24) :: buffer
    write(buffer, '(I0)') value
    out = trim(buffer)
  end function

  ! The shortest text that reads back as the same binary64 number: plain decimal for exponents -5 to 15, else m.mmme-x.
  function text(value) result(out)
    real(dp), intent(in) :: value
    character(:), allocatable :: out
    character(40) :: buffer, format
    character(:), allocatable :: digits
    real(dp) :: back
    integer :: precision, exponent, point, n
    if (value == 0.0_dp) then
      out = '0'
      return
    end if
    do precision = 0, 16
      write(format, '(A,I0,A)') '(ES40.', precision, 'E3)'
      write(buffer, format) abs(value)
      read(buffer, *) back
      if (back == abs(value)) exit
    end do
    buffer = adjustl(buffer)
    point = index(buffer, 'E')
    read(buffer(point + 1:), *) exponent
    digits = buffer(1:1) // trim(buffer(3:point - 1))   ! the significant digits without the point
    if (precision == 0) digits = buffer(1:1)
    n = len(digits)
    if (exponent >= -5 .and. exponent < 16) then
      if (exponent < 0) then
        out = '0.' // repeat('0', -exponent - 1) // digits
      else if (n <= exponent + 1) then
        out = digits // repeat('0', exponent + 1 - n)
      else
        out = digits(1:exponent + 1) // '.' // digits(exponent + 2:)
      end if
    else
      out = digits(1:1)
      if (n > 1) out = out // '.' // digits(2:)
      out = out // 'e' // trim(adjustl(signed(exponent)))
    end if
    if (value < 0.0_dp) out = '-' // out
  end function

  function signed(value) result(out)
    integer, intent(in) :: value
    character(8) :: out
    write(out, '(SP,I0)') value
  end function

  ! `value` to `digits` significant digits, without trailing zeros.
  function shown(value, digits) result(out)
    real(dp), intent(in) :: value
    integer, intent(in) :: digits
    character(:), allocatable :: out
    character(40) :: buffer, format
    real(dp) :: rounded
    write(format, '(A,I0,A)') '(ES40.', digits - 1, 'E3)'
    write(buffer, format) value
    read(buffer, *) rounded
    out = text(rounded)
  end function

  subroutine open_text(unit, path, status, message)
    integer, intent(out) :: unit, status
    character(*), intent(in) :: path
    character(:), allocatable, intent(inout) :: message
    integer :: code
    open(newunit=unit, file=path, status='replace', action='write', iostat=code)
    status = merge(GW_OK, GW_IO, code == 0)
    if (code /= 0) message = path // ': cannot be written'
  end subroutine

  subroutine write_tables(model, sol, directory, status, message)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    character(*), intent(in) :: directory
    integer, intent(out) :: status
    character(:), allocatable, intent(out) :: message
    integer :: unit, k, n
    integer(8) :: i, step
    character(:), allocatable :: line
    message = ''
    call execute_command_line("mkdir -p '" // trim(directory) // "'", exitstat=status)
    if (status /= 0) then
      status = GW_IO
      message = trim(directory) // ': cannot create the directory'
      return
    end if
    call open_text(unit, trim(directory) // '/heads.csv', status, message)
    if (status /= GW_OK) return
    write(unit, '(A)') 'step,time_day,x_m,head_m'
    do n = 1, size(sol%output_steps)
      step = sol%output_steps(n)
      do i = 1, sol%cells
        write(unit, '(A)') itoa(step) // ',' // text(real(step, dp) * model%dt_day) // ',' // text(sol%x_m(i)) // ',' // text(sol%heads(i, n))
      end do
    end do
    close(unit)
    call open_text(unit, trim(directory) // '/budget.csv', status, message)
    if (status /= GW_OK) return
    write(unit, '(A)') 'step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day'
    do step = 1, sol%steps
      line = itoa(step) // ',' // text(real(step, dp) * model%dt_day)
      do k = 1, 6
        line = line // ',' // text(sol%budget(k, step))
      end do
      write(unit, '(A)') line
    end do
    close(unit)
  end subroutine

  ! The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement".
  function exact_head(x, length, time, diffusivity, left, right) result(head)
    real(dp), intent(in) :: x, length, time, diffusivity, left, right
    real(dp) :: head, u, tau, terms(16)
    integer :: k
    u = x / length
    tau = diffusivity * time / length**2
    do k = 1, 16
      terms(k) = 2.0_dp * sin(k * pi * u) * exp(-(k * pi)**2 * tau) / (k * pi)
    end do
    head = right + (left - right) * (1.0_dp - u - fsum(terms))
  end function

  function escape(content) result(out)
    character(*), intent(in) :: content
    character(:), allocatable :: out
    integer :: i
    out = ''
    do i = 1, len(content)
      select case (content(i:i))
      case ('&'); out = out // '&amp;'
      case ('<'); out = out // '&lt;'
      case ('>'); out = out // '&gt;'
      case ('"'); out = out // '&quot;'
      case default; out = out // content(i:i)
      end select
    end do
  end function

  function join(values) result(out)
    real(dp), intent(in) :: values(:)
    character(:), allocatable :: out
    integer :: i
    out = ''
    do i = 1, size(values)
      if (i > 1) out = out // ' '
      out = out // text(values(i))
    end do
  end function

  ! Write the positive-time model profiles of a solved case to an SVG file.
  subroutine write_svg(model, sol, path, status, message)
    type(cj_case), intent(in) :: model
    type(solution_t), intent(in) :: sol
    character(*), intent(in) :: path
    integer, intent(out) :: status
    character(:), allocatable, intent(out) :: message
    type :: curve
      integer(8) :: step
      real(dp) :: time
      logical :: exact
      real(dp), allocatable :: xs(:), heads(:)
    end type
    type(curve), allocatable :: curves(:), grown(:)
    character(:), allocatable :: name, color, dash, points
    character(len=7), parameter :: palette(5) = ['#1251a0', '#a84515', '#137354', '#7e3987', '#57530d']
    integer(8), allocatable :: seen(:)
    real(dp), allocatable :: xs(:), hs(:)
    real(dp) :: length, diffusivity, time, low, high, pad, fraction, value, row
    real(dp), parameter :: left = 82.0_dp, top = 42.0_dp, width = 526.0_dp, height = 300.0_dp
    real(dp) :: bottom, legend
    logical :: reference
    integer :: unit, index, n, i, slot, known
    integer(8) :: step
    message = ''
    length = model%length_m
    diffusivity = model%thickness_m * model%k_left_m_day / model%storativity
    reference = model%left_is_head /= 0 .and. model%right_is_head /= 0 .and. model%right_value == model%initial_head_m &
      .and. model%k_left_m_day == model%k_right_m_day .and. model%recharge_m_day == 0.0_dp .and. model%well_extraction_m2_day == 0.0_dp
    allocate(curves(0))
    do index = 1, size(sol%output_steps)
      step = sol%output_steps(index)
      if (step == 0) cycle
      time = real(step, dp) * model%dt_day
      grown = [curves, curve(step, time, .false., sol%x_m, sol%heads(:, index))]
      call move_alloc(grown, curves)
      if (reference .and. diffusivity * time / length**2 >= 0.025_dp) then
        xs = [0.0_dp, sol%x_m, length]
        allocate(hs(size(xs)))
        do i = 1, size(xs)
          hs(i) = exact_head(xs(i), length, time, diffusivity, model%left_value, model%right_value)
        end do
        grown = [curves, curve(step, time, .true., xs, hs)]
        call move_alloc(grown, curves)
        deallocate(hs)
      end if
    end do
    if (size(curves) == 0) then
      status = GW_CASE
      message = 'the plot needs at least one positive output step'
      return
    end if
    low = huge(1.0_dp)
    high = -huge(1.0_dp)
    do n = 1, size(curves)
      low = min(low, minval(curves(n)%heads))
      high = max(high, maxval(curves(n)%heads))
    end do
    pad = 0.05_dp * merge(max(abs(high), 1.0_dp), high - low, high - low == 0.0_dp)
    low = low - pad
    high = high + pad
    bottom = top + height
    legend = bottom + 84.0_dp
    call open_text(unit, path, status, message)
    if (status /= GW_OK) return
    write(unit, '(A)') '<?xml version="1.0" encoding="utf-8"?>'
    write(unit, '(A)') '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 650 ' // text(legend + 24.0_dp * size(curves)) &
      // '" font-family="sans-serif" font-size="13" role="img" aria-label="Groundwater head profiles">'
    write(unit, '(A)') '<title>' // escape('Groundwater head profiles, ' // case_id(model)) // '</title>'
    write(unit, '(A)') '<rect width="100%" height="100%" fill="white"/>'
    do index = 0, 4
      fraction = index / 4.0_dp
      value = low + (high - low) * fraction
      call line(left, sy(value), left + width, sy(value), '#e2e8f0', '')
      call label(left - 9.0_dp, sy(value) + 4.0_dp, shown(value, 3), ' text-anchor="end"')
      call label(sx(length * fraction), bottom + 19.0_dp, shown(length * fraction, 3), ' text-anchor="middle"')
    end do
    call line(left, top, left, bottom, '#334155', '')
    call line(left, bottom, left + width, bottom, '#334155', '')
    call label(345.0_dp, bottom + 44.0_dp, 'Distance (m)', ' text-anchor="middle"')
    call label(24.0_dp, 192.0_dp, 'Head (m)', ' transform="rotate(-90 24 192)" text-anchor="middle"')
    call label(left, legend - 20.0_dp, 'Time (days)', ' font-weight="bold"')
    allocate(seen(0))
    known = 0
    do n = 1, size(curves)
      slot = 0
      do i = 1, known
        if (seen(i) == curves(n)%step) slot = i
      end do
      if (slot == 0) then
        seen = [seen, curves(n)%step]
        known = known + 1
        slot = known
      end if
      color = palette(mod(slot - 1, 5) + 1)
      dash = ''
      if (curves(n)%exact) dash = ' stroke-dasharray="6 4"'
      name = merge('Exact', 'Model', curves(n)%exact) // ', ' // shown(curves(n)%time, 6) // ' days'
      row = legend + 23.0_dp * (n - 1)
      points = ''
      do i = 1, size(curves(n)%xs)
        if (i > 1) points = points // ' '
        points = points // shown(sx(curves(n)%xs(i)), 12) // ',' // shown(sy(curves(n)%heads(i)), 12)
      end do
      write(unit, '(A)') '<polyline points="' // points // '" fill="none" stroke="' // color // '" stroke-width="2"' // dash &
        // ' data-kind="' // merge('exact', 'model', curves(n)%exact) // '" data-step="' // itoa(curves(n)%step) &
        // '" data-time-day="' // text(curves(n)%time) // '" data-x-m="' // join(curves(n)%xs) // '" data-head-m="' &
        // join(curves(n)%heads) // '"><title>' // escape(name) // '</title></polyline>'
      call line(left, row - 4.0_dp, left + 26.0_dp, row - 4.0_dp, color, dash)
      call label(left + 36.0_dp, row, name, '')
    end do
    write(unit, '(A)') '</svg>'
    close(unit)
  contains
    real(dp) function sx(x)
      real(dp), intent(in) :: x
      sx = left + width * x / length
    end function
    real(dp) function sy(h)
      real(dp), intent(in) :: h
      sy = top + height * (high - h) / (high - low)
    end function
    subroutine line(x0, y0, x1, y1, stroke, extra)
      real(dp), intent(in) :: x0, y0, x1, y1
      character(*), intent(in) :: stroke, extra
      write(unit, '(A)') '<line x1="' // text(x0) // '" y1="' // text(y0) // '" x2="' // text(x1) // '" y2="' // text(y1) &
        // '" stroke="' // stroke // '"' // extra // '/>'
    end subroutine
    subroutine label(x, y, content, attributes)
      real(dp), intent(in) :: x, y
      character(*), intent(in) :: content, attributes
      write(unit, '(A)') '<text x="' // text(x) // '" y="' // text(y) // '"' // attributes // '>' // escape(content) // '</text>'
    end subroutine
  end subroutine
end module
