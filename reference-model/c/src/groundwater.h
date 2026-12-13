/* SPDX-License-Identifier: MIT */
/* Copyright (c) 2026 Anthony Kendall and the Cairn contributors */
#ifndef GROUNDWATER_H
#define GROUNDWATER_H

#include "case_json.h"

enum { GW_OK = 0, GW_CASE = 1, GW_BALANCE = 2, GW_IO = 3 };

/* The cell centers, the heads at each requested step, and the budget row of every step. */
typedef struct gw_solution {
    int cells;
    long steps;
    int n_output;
    long output_steps[CJ_MAX_STEPS];
    double *x_m;      /* cells */
    double *heads;    /* n_output rows of cells, in output order */
    double *budget;   /* steps rows of 6: left, right, recharge, well, storage, residual */
    double phase_seconds[3]; /* wall seconds of setup, the time steps and the balance checks */
} gw_solution;

int gw_solve(const cj_case *model, gw_solution *solution, char *error);
void gw_free(gw_solution *solution);
/* The heads at output step `step`, or NULL when it was not requested. */
const double *gw_head(const gw_solution *solution, long step);
int gw_write_tables(const cj_case *model, const gw_solution *solution, const char *directory, char *error);
int gw_write_svg(const cj_case *model, const gw_solution *solution, const char *path, char *error);
/* The public run (tables) or plot (SVG) command on a case file: returns 0 or a nonzero status with the reason in
   `error`, and writes nothing when the case is refused. */
int gw_execute(const char *command, const char *case_path, const char *destination, char *error);
/* A number with 17 significant digits (%.17g), which reads back as the same binary64 number. */
void gw_text(double value, char *out, size_t size);

#endif
