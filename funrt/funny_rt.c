#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int len;
    int data[];
} Arr;

int funny_main(int argc, char **argv);

static void die(const char *msg) {
    printf("exception: %s\n", msg);
    fflush(stdout);
    exit(1);
}

static Arr *alloc_arr(int n) {
    Arr *a = malloc(sizeof(Arr) + (size_t)n * sizeof(int));
    if (!a) die("out of memory");
    a->len = n;
    return a;
}

void *fr_empty(void) { return alloc_arr(0); }

int fr_len(void *a) { return ((Arr *)a)->len; }

int fr_get(void *p, int i) {
    Arr *a = p;
    if (i < 0 || i >= a->len) die("array index out of bounds");
    return a->data[i];
}

void *fr_with(void *p, int i, int v) {
    Arr *a = p;
    if (i < 0 || i == INT_MAX) die("array index out of bounds");
    int n = a->len > i + 1 ? a->len : i + 1;
    Arr *r = alloc_arr(n);
    memcpy(r->data, a->data, (size_t)a->len * sizeof(int));
    memset(r->data + a->len, 0, (size_t)(n - a->len) * sizeof(int));
    r->data[i] = v;
    return r;
}

int fr_div(int a, int b) {
    if (b == 0) die("/ by zero");
    if (b == -1) return (int)(0u - (unsigned)a);
    return a / b;
}

void fr_trap(void) { die("assertion failed"); }

void fr_usage(void) { die("wrong number of arguments"); }

int fr_arg_int(char **argv, int k) { return atoi(argv[k]); }

void *fr_arg_arr(char **argv, int k) {
    const char *s = argv[k];
    int cap = 8, n = 0;
    int *buf = malloc(cap * sizeof(int));
    while (*s && *s != ']') {
        char *e;
        long v = strtol(s, &e, 10);
        if (e == s) {
            s++;
            continue;
        }
        if (n == cap) {
            cap *= 2;
            buf = realloc(buf, cap * sizeof(int));
        }
        buf[n++] = (int)v;
        s = e;
    }
    Arr *a = alloc_arr(n);
    memcpy(a->data, buf, (size_t)n * sizeof(int));
    free(buf);
    return a;
}

void fr_print_int(int v) { printf("%d", v); }

void fr_print_arr(void *p) {
    Arr *a = p;
    printf("[");
    for (int i = 0; i < a->len; i++) printf(i ? ", %d" : "%d", a->data[i]);
    printf("]");
}

void fr_open(void) { printf("["); }
void fr_sep(void) { printf(", "); }
void fr_close(void) { printf("]"); }
void fr_nl(void) { printf("\n"); }

int main(int argc, char **argv) { return funny_main(argc, argv); }
