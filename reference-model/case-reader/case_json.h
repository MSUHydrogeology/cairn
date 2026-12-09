/* SPDX-License-Identifier: MIT */
/* Copyright (c) 2026 Anthony Kendall and the Cairn contributors */
#ifndef CASE_JSON_H
#define CASE_JSON_H

#define CJ_MAX_STEPS 256
#define CJ_ERROR 256

/* One case of SPEC.md, read from a file whose every field is required and whose every other field is refused. */
typedef struct cj_case {
    char id[64];
    double length_m;
    long cells;
    double thickness_m, storativity, interface_m, k_left_m_day, k_right_m_day, initial_head_m;
    int left_is_head;
    double left_value;
    int right_is_head;
    double right_value;
    double recharge_m_day, well_x_m, well_extraction_m2_day, dt_day;
    long steps;
    int n_output;
    long output_steps[CJ_MAX_STEPS];
} cj_case;

#ifdef __cplusplus
extern "C" {
#endif
/* The number of cases in the array `key` of the file (a study or workload), or -1 with a message in `error`. */
int cj_count(const char *path, const char *key, char *error);
/* Read case `index` of the array `key` (a null or empty `key`: the file is one case); 0 on success, else -1. */
int cj_case_at(const char *path, const char *key, int index, cj_case *out, char *error);
/* Read a whole-number field of a workload file (`warmups` or `repetitions`); 0 on success, else -1. */
int cj_integer(const char *path, const char *key, long *out, char *error);
#ifdef __cplusplus
}
#endif

#endif
