#include "tinyfmt.h"

#include <stdint.h>

// 64-bit integers (%lld / %llu) need 64-bit division, about 1.6 KB on RV32: off unless asked for.
#ifdef TINYFMT_LONG_LONG
typedef uint64_t uval_t;
typedef int64_t sval_t;
#else
typedef uint32_t uval_t;
typedef int32_t sval_t;
#endif

namespace tinyfmt {
namespace {

struct Out {
    char* buf;
    size_t size;
    size_t n = 0;
    void put(char c) {
        if (n + 1 < size) buf[n] = c;
        n++;
    }
};

// Writes prefix (sign or nothing) and the digits body, padded to width.
void emit(Out& o, const char* prefix, const char* body, int body_len, int width, bool left, bool zero) {
    int plen = 0;
    while (prefix[plen]) plen++;
    int pad = width - plen - body_len;
    if (pad < 0) pad = 0;
    if (!left && !zero)
        for (int i = 0; i < pad; i++) o.put(' ');
    for (int i = 0; i < plen; i++) o.put(prefix[i]);
    if (!left && zero)
        for (int i = 0; i < pad; i++) o.put('0');
    for (int i = 0; i < body_len; i++) o.put(body[i]);
    if (left)
        for (int i = 0; i < pad; i++) o.put(' ');
}

// Digits of v in base 10 or 16, at least min_digits long. Returns the length.
int digits(char* out, uval_t v, unsigned base, bool upper, int min_digits) {
    char tmp[24];
    int n = 0;
    do {
        unsigned d = static_cast<unsigned>(v % base);
        tmp[n++] = static_cast<char>(d < 10 ? '0' + d : (upper ? 'A' : 'a') + d - 10);
        v /= base;
    } while (v);
    while (n < min_digits && n < 20) tmp[n++] = '0';
    for (int i = 0; i < n; i++) out[i] = tmp[n - 1 - i];
    return n;
}

}  // namespace

int vformat(char* buf, size_t size, const char* fmt, va_list ap) {
    Out o{buf, size};
    for (const char* p = fmt; *p; p++) {
        if (*p != '%') {
            o.put(*p);
            continue;
        }
        p++;
        bool left = false, plus = false, space = false, zero = false;
        for (;; p++) {
            if (*p == '-') left = true;
            else if (*p == '+') plus = true;
            else if (*p == ' ') space = true;
            else if (*p == '0') zero = true;
            else break;
        }
        int width = 0;
        if (*p == '*') {
            width = va_arg(ap, int);
            p++;
        } else
            while (*p >= '0' && *p <= '9') width = width * 10 + (*p++ - '0');
        int prec = -1;
        if (*p == '.') {
            p++;
            prec = 0;
            if (*p == '*') {
                prec = va_arg(ap, int);
                p++;
            } else
                while (*p >= '0' && *p <= '9') prec = prec * 10 + (*p++ - '0');
        }
        int lng = 0;
        while (*p == 'l') {
            lng++;
            p++;
        }
        char body[48];
        const char* sign = "";
        switch (*p) {
            case 'd':
            case 'i': {
                sval_t v = lng >= 2 ? static_cast<sval_t>(va_arg(ap, long long)) : lng ? va_arg(ap, long) : va_arg(ap, int);
                uval_t m = v < 0 ? 0 - static_cast<uval_t>(v) : static_cast<uval_t>(v);
                sign = v < 0 ? "-" : plus ? "+" : space ? " " : "";
                emit(o, sign, body, digits(body, m, 10, false, prec < 0 ? 1 : prec), width, left, zero && prec < 0);
                break;
            }
            case 'u':
            case 'x':
            case 'X': {
                uval_t v = lng >= 2 ? static_cast<uval_t>(va_arg(ap, unsigned long long))
                             : lng   ? va_arg(ap, unsigned long)
                                     : va_arg(ap, unsigned int);
                emit(o, "", body, digits(body, v, *p == 'u' ? 10 : 16, *p == 'X', prec < 0 ? 1 : prec), width,
                     left, zero && prec < 0);
                break;
            }
            case 'c':
                body[0] = static_cast<char>(va_arg(ap, int));
                emit(o, "", body, 1, width, left, false);
                break;
            case 's': {
                const char* s = va_arg(ap, const char*);
                if (!s) s = "(null)";
                int len = 0;
                while (s[len] && (prec < 0 || len < prec)) len++;
                int pad = width > len ? width - len : 0;
                if (!left)
                    for (int i = 0; i < pad; i++) o.put(' ');
                for (int i = 0; i < len; i++) o.put(s[i]);
                if (left)
                    for (int i = 0; i < pad; i++) o.put(' ');
                break;
            }
            case 'f':
            case 'F': {
                // Float arithmetic only: the values are floats anyway, and double maths would pull
                // several KB of soft-float routines into the CH32X035 image.
                float v = static_cast<float>(va_arg(ap, double));
                if (prec < 0) prec = 6;
                if (prec > 6) prec = 6;
                bool neg = v < 0 || (v == 0 && 1 / v < 0);
                if (neg) v = -v;
                int len;
                if (v != v) {
                    len = 3;
                    body[0] = 'n', body[1] = 'a', body[2] = 'n';
                    neg = false;
                } else if (v >= 1e9f) {
                    len = 3;
                    body[0] = 'o', body[1] = 'v', body[2] = 'f';
                } else {
                    uint32_t scale = 1;
                    for (int i = 0; i < prec; i++) scale *= 10;
                    uint32_t ip = static_cast<uint32_t>(v);
                    float frac = v - static_cast<float>(ip);   // exact in float
                    uint32_t fp = static_cast<uint32_t>(frac * static_cast<float>(scale) + 0.5f);
                    if (fp >= scale) {   // rounded up into the integer part
                        fp -= scale;
                        ip++;
                    }
                    len = digits(body, ip, 10, false, 1);
                    if (prec > 0) {
                        body[len++] = '.';
                        len += digits(body + len, fp, 10, false, prec);
                    }
                }
                sign = neg ? "-" : plus ? "+" : space ? " " : "";
                emit(o, sign, body, len, width, left, zero && body[0] >= '0' && body[0] <= '9');
                break;
            }
            case '%':
                o.put('%');
                break;
            case '\0':
                p--;   // a lone '%' at the end
                break;
            default:   // unsupported conversion: print it as is
                o.put('%');
                o.put(*p);
        }
    }
    if (size) buf[o.n < size ? o.n : size - 1] = '\0';
    return static_cast<int>(o.n);
}

float parseFloat(const char* s) {
    while (*s == ' ' || *s == '\t') s++;
    bool neg = *s == '-';
    if (*s == '-' || *s == '+') s++;
    float v = 0, scale = 1;
    bool any = false, dot = false;
    for (;; s++) {
        if (*s >= '0' && *s <= '9') {
            any = true;
            if (dot) scale *= 0.1f;
            v = dot ? v + (*s - '0') * scale : v * 10 + (*s - '0');
        } else if (*s == '.' && !dot) {
            dot = true;
        } else {
            break;
        }
    }
    if (!any) return __builtin_nanf("");
    return neg ? -v : v;
}

int format(char* buf, size_t size, const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    int r = vformat(buf, size, fmt, ap);
    va_end(ap);
    return r;
}

}  // namespace tinyfmt
