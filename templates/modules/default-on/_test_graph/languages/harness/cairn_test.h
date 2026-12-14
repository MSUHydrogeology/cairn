// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - CAIRN_CASE registers a test case, CAIRN_CHECK records a failed check without stopping the case, CAIRN_SKIP(why)
//   marks the case incomplete with its reason and line, and CAIRN_CLOSE defines the main that runs every registered
//   case once.
// - The report writer behind these macros is cairn_test.c, which both C and C++ tests link.
#ifndef CAIRN_TEST_H
#define CAIRN_TEST_H

#ifdef __cplusplus
extern "C" {
#endif
void cairn_register(const char *name, void (*body)(void));
void cairn_check(int ok, const char *text, const char *file, int line);
void cairn_skip(const char *why, int line);
int cairn_open(const char *origin, const char *version);
void cairn_begin(const char *name);
void cairn_end(void);
int cairn_close(void);
int cairn_run(const char *origin, const char *version);
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
#include <exception>
// An exception that leaves a case body fails that case; the next case still runs.
#define CAIRN_CASE(name) \
    static void name##_body(void); \
    static void name(void) { \
        try { name##_body(); } \
        catch (const std::exception &error_) { cairn_check(0, error_.what(), __FILE__, __LINE__); } \
        catch (...) { cairn_check(0, "an unknown exception", __FILE__, __LINE__); } \
    } \
    __attribute__((constructor)) static void cairn_register_##name(void) { cairn_register(#name, name); } \
    static void name##_body(void)
#else
#define CAIRN_CASE(name) \
    static void name(void); \
    __attribute__((constructor)) static void cairn_register_##name(void) { cairn_register(#name, name); } \
    static void name(void)
#endif
#define CAIRN_CHECK(condition) cairn_check((condition) ? 1 : 0, #condition, __FILE__, __LINE__)
#define CAIRN_SKIP(why) cairn_skip(why, __LINE__)
#define CAIRN_CLOSE() int main(void) { return cairn_run(__FILE__, __VERSION__); }

#endif
