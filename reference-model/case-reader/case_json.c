// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include <ctype.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "case_json.h"

enum kind { NUMBER, STRING, ARRAY, OBJECT };

typedef struct node {
    enum kind kind;
    double number;
    char *text;
    int count;
    char **keys;
    struct node **items;
} node;

typedef struct {
    const char *at;
    char *error;
    int failed;
} parser;

static int fail(parser *p, const char *message) {
    if (!p->failed) snprintf(p->error, CJ_ERROR, "%s", message);
    p->failed = 1;
    return 0;
}

static void release(node *n) {
    if (!n) return;
    free(n->text);
    for (int i = 0; i < n->count; i++) {
        if (n->keys) free(n->keys[i]);
        release(n->items[i]);
    }
    free(n->keys);
    free(n->items);
    free(n);
}

static void space(parser *p) { while (isspace((unsigned char)*p->at)) p->at++; }

static node *value(parser *p, int depth);

static char *string_text(parser *p) {
    if (*p->at != '"') { fail(p, "a JSON string is expected"); return NULL; }
    const char *start = ++p->at;
    while (*p->at && *p->at != '"') {
        if (*p->at == '\\' || (unsigned char)*p->at < 0x20) { fail(p, "an escape or control character in a string"); return NULL; }
        p->at++;
    }
    if (*p->at != '"') { fail(p, "an unterminated JSON string"); return NULL; }
    size_t length = (size_t)(p->at - start);
    char *copy = malloc(length + 1);
    memcpy(copy, start, length);
    copy[length] = 0;
    p->at++;
    return copy;
}

static void push(node *n, char *key, node *item) {
    n->items = realloc(n->items, sizeof(node *) * (size_t)(n->count + 1));
    n->keys = n->kind == OBJECT ? realloc(n->keys, sizeof(char *) * (size_t)(n->count + 1)) : NULL;
    if (n->keys) n->keys[n->count] = key;
    n->items[n->count++] = item;
}

static node *value(parser *p, int depth) {
    space(p);
    if (depth > 8) { fail(p, "JSON nested too deeply"); return NULL; }
    node *n = calloc(1, sizeof(node));
    char c = *p->at;
    if (c == '"') {
        n->kind = STRING;
        n->text = string_text(p);
    } else if (c == '[' || c == '{') {
        n->kind = c == '[' ? ARRAY : OBJECT;
        p->at++;
        space(p);
        if (*p->at == (c == '[' ? ']' : '}')) { p->at++; return n; }
        for (;;) {
            char *key = NULL;
            space(p);
            if (c == '{') {
                key = string_text(p);
                space(p);
                if (!key || *p->at++ != ':') { free(key); fail(p, "a JSON object member is malformed"); break; }
                for (int i = 0; i < n->count; i++)
                    if (!strcmp(n->keys[i], key)) { free(key); key = NULL; fail(p, "a JSON key is repeated"); break; }
                if (!key) break;
            }
            node *item = value(p, depth + 1);
            if (!item) { free(key); break; }
            push(n, key, item);
            space(p);
            if (*p->at == ',') { p->at++; continue; }
            if (*p->at++ == (c == '[' ? ']' : '}')) return n;
            fail(p, "a JSON array or object is not closed");
            break;
        }
        release(n);
        return NULL;
    } else if (c == '-' || isdigit((unsigned char)c)) {
        char *end;
        const char *q = p->at;
        if (*q == '-') q++;
        if (!isdigit((unsigned char)*q) || (*q == '0' && isdigit((unsigned char)q[1]))) { fail(p, "a malformed JSON number"); release(n); return NULL; }
        n->kind = NUMBER;
        n->number = strtod(p->at, &end);
        if (end == p->at || !isfinite(n->number)) { fail(p, "a JSON number is not finite"); release(n); return NULL; }
        p->at = end;
    } else {
        fail(p, "a JSON value this reader does not accept");
        release(n);
        return NULL;
    }
    if (p->failed) { release(n); return NULL; }
    return n;
}

static node *parse_file(const char *path, char *error) {
    FILE *file = fopen(path, "rb");
    if (!file) { snprintf(error, CJ_ERROR, "%s: cannot be read", path); return NULL; }
    fseek(file, 0, SEEK_END);
    long size = ftell(file);
    rewind(file);
    if (size < 0 || size > (1 << 22)) { fclose(file); snprintf(error, CJ_ERROR, "%s: over the size limit", path); return NULL; }
    char *text = malloc((size_t)size + 1);
    size_t got = fread(text, 1, (size_t)size, file);
    fclose(file);
    text[got] = 0;
    parser p = {text, error, 0};
    node *root = value(&p, 0);
    if (root) {
        space(&p);
        if (*p.at) { release(root); root = NULL; fail(&p, "text follows the JSON value"); }
    }
    free(text);
    if (!root) { char copy[CJ_ERROR]; snprintf(copy, sizeof copy, "%s", error); snprintf(error, CJ_ERROR, "%s: %s", path, copy); }
    return root;
}

static node *member(const node *object, const char *key) {
    for (int i = 0; i < object->count; i++)
        if (!strcmp(object->keys[i], key)) return object->items[i];
    return NULL;
}

/* Every member of `object` must be one of the `n` names, and every name must be present. */
static int closed(const node *object, const char *const *names, int n, const char *what, char *error) {
    if (object->kind != OBJECT) { snprintf(error, CJ_ERROR, "%s must be a JSON object", what); return 0; }
    for (int i = 0; i < object->count; i++) {
        int known = 0;
        for (int j = 0; j < n; j++) known |= !strcmp(object->keys[i], names[j]);
        if (!known) { snprintf(error, CJ_ERROR, "%s holds the unknown field %s", what, object->keys[i]); return 0; }
    }
    for (int j = 0; j < n; j++)
        if (!member(object, names[j])) { snprintf(error, CJ_ERROR, "%s is required in %s", names[j], what); return 0; }
    return 1;
}

static int number(const node *object, const char *key, double *out, char *error) {
    const node *n = member(object, key);
    if (!n || n->kind != NUMBER) { snprintf(error, CJ_ERROR, "%s must be a finite number", key); return 0; }
    *out = n->number;
    return 1;
}

static int whole(const node *object, const char *key, long *out, char *error) {
    double v;
    if (!number(object, key, &v, error)) return 0;
    if (v != floor(v) || fabs(v) > 9e15) { snprintf(error, CJ_ERROR, "%s must be a whole number", key); return 0; }
    *out = (long)v;
    return 1;
}

static int boundary(const node *object, const char *key, int *head, double *value_out, char *error) {
    static const char *const names[] = {"kind", "value"};
    const node *side = member(object, key);
    const node *kind;
    if (!side || !closed(side, names, 2, key, error)) { if (side) return 0; snprintf(error, CJ_ERROR, "%s is required", key); return 0; }
    kind = member(side, "kind");
    if (kind->kind != STRING || (strcmp(kind->text, "head") && strcmp(kind->text, "inflow"))) {
        snprintf(error, CJ_ERROR, "%s.kind must be head or inflow", key);
        return 0;
    }
    *head = !strcmp(kind->text, "head");
    return number(side, "value", value_out, error);
}

static int to_case(const node *object, cj_case *out, char *error) {
    static const char *const names[] = {"id", "length_m", "cells", "thickness_m", "storativity", "interface_m", "k_left_m_day",
                                        "k_right_m_day", "initial_head_m", "left", "right", "recharge_m_day", "well", "dt_day",
                                        "steps", "output_steps"};
    static const char *const well[] = {"x_m", "extraction_m2_day"};
    if (!closed(object, names, 16, "the case", error)) return 0;
    const node *id = member(object, "id"), *steps = member(object, "output_steps"), *pump = member(object, "well");
    if (id->kind != STRING || strlen(id->text) >= sizeof out->id) { snprintf(error, CJ_ERROR, "id must be a string of under 64 bytes"); return 0; }
    memset(out, 0, sizeof *out);
    strcpy(out->id, id->text);
    if (!number(object, "length_m", &out->length_m, error) || !whole(object, "cells", &out->cells, error)
        || !number(object, "thickness_m", &out->thickness_m, error) || !number(object, "storativity", &out->storativity, error)
        || !number(object, "interface_m", &out->interface_m, error) || !number(object, "k_left_m_day", &out->k_left_m_day, error)
        || !number(object, "k_right_m_day", &out->k_right_m_day, error) || !number(object, "initial_head_m", &out->initial_head_m, error)
        || !boundary(object, "left", &out->left_is_head, &out->left_value, error)
        || !boundary(object, "right", &out->right_is_head, &out->right_value, error)
        || !number(object, "recharge_m_day", &out->recharge_m_day, error) || !closed(pump, well, 2, "well", error)
        || !number(pump, "x_m", &out->well_x_m, error) || !number(pump, "extraction_m2_day", &out->well_extraction_m2_day, error)
        || !number(object, "dt_day", &out->dt_day, error) || !whole(object, "steps", &out->steps, error)) return 0;
    if (steps->kind != ARRAY || steps->count > CJ_MAX_STEPS) { snprintf(error, CJ_ERROR, "output_steps must be an array of at most %d steps", CJ_MAX_STEPS); return 0; }
    for (int i = 0; i < steps->count; i++) {
        double v = steps->items[i]->kind == NUMBER ? steps->items[i]->number : -1.0;
        if (v < 0 || v != floor(v) || v > 9e15) { snprintf(error, CJ_ERROR, "output_steps must hold whole numbers"); return 0; }
        out->output_steps[i] = (long)v;
    }
    out->n_output = steps->count;
    return 1;
}

static const node *array_of(const node *root, const char *key, char *error) {
    static const char *const allowed[] = {"space", "time", "cases", "warmups", "repetitions"};
    for (int i = 0; i < root->count; i++) {
        int known = 0;
        for (int j = 0; j < 5; j++) known |= !strcmp(root->keys[i], allowed[j]);
        if (!known) { snprintf(error, CJ_ERROR, "the file holds the unknown field %s", root->keys[i]); return NULL; }
    }
    const node *found = member(root, key);
    if (!found || found->kind != ARRAY) snprintf(error, CJ_ERROR, "%s must be an array of cases", key);
    return found && found->kind == ARRAY ? found : NULL;
}

// Promises:
// - cj_count reads the study and workload files (the arrays space, time and cases) and refuses any other top-level
//   field.
int cj_count(const char *path, const char *key, char *error) {
    node *root = parse_file(path, error);
    if (!root) return -1;
    const node *list = root->kind == OBJECT ? array_of(root, key, error) : NULL;
    int count = list ? list->count : -1;
    if (!list && root->kind != OBJECT) snprintf(error, CJ_ERROR, "%s: the file is not a JSON object", path);
    release(root);
    return count;
}

// Promises:
// - cj_case_at reads one case of the closed schema in SPEC.md from a JSON file and refuses a missing field, an
//   unknown field, a wrong type, a repeated key, a nonfinite or non-integral number, and more than CJ_MAX_STEPS
//   output steps.
int cj_case_at(const char *path, const char *key, int index, cj_case *out, char *error) {
    node *root = parse_file(path, error);
    int status = -1;
    if (!root) return -1;
    const node *object = root;
    if (key && *key) {
        const node *list = root->kind == OBJECT ? array_of(root, key, error) : NULL;
        if (list && index >= 0 && index < list->count) object = list->items[index];
        else { if (list) snprintf(error, CJ_ERROR, "%s has no case %d", key, index); object = NULL; }
    }
    if (object && to_case(object, out, error)) status = 0;
    release(root);
    return status;
}

// Promises:
// - cj_integer reads the workload files (the whole numbers warmups and repetitions) and refuses any other top-level
//   field.
int cj_integer(const char *path, const char *key, long *out, char *error) {
    node *root = parse_file(path, error);
    int status = -1;
    if (!root) return -1;
    if (root->kind == OBJECT && array_of(root, "cases", error) && whole(root, key, out, error)) status = 0;
    release(root);
    return status;
}
