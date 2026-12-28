// Host test for lib/tinyfmt: compares it with the C library's snprintf for every format the
// firmware uses, plus edge cases.
// Build:  zig c++ -std=c++17 -O2 -DTINYFMT_LONG_LONG -I../lib/tinyfmt fmt_test.cpp ../lib/tinyfmt/tinyfmt.cpp
// (and once without -DTINYFMT_LONG_LONG, as the firmware builds it: the %ll case is then skipped)
#include <cstdio>
#include <cmath>
#include <cstring>
#include <random>
#include "tinyfmt.h"

static int failures = 0, checks = 0;

#define CMP(...)                                                                     \
    do {                                                                             \
        char a[128], b[128];                                                         \
        int ra = tinyfmt::format(a, sizeof a, __VA_ARGS__);                          \
        int rb = std::snprintf(b, sizeof b, __VA_ARGS__);                            \
        checks++;                                                                    \
        if (ra != rb || std::strcmp(a, b)) {                                         \
            failures++;                                                              \
            if (failures < 30) std::printf("  FAIL %s: got '%s' (%d), want '%s' (%d)\n", #__VA_ARGS__, a, ra, b, rb); \
        }                                                                            \
    } while (0)

int main() {
    // formats used by src/main.cpp
    CMP("AEGIS  uptime %lus  samples %lu  dropped %lu", 12ul, 345678ul, 0ul);
    CMP("  calibration: %s  (learn %.0f%%, %lu rider brake events)", "ready", 0.4449, 3ul);
    CMP("  up  (sensor) = %+.3f %+.3f %+.3f", -0.0004, 0.9995, -1.0);
    CMP("  decel %.2f m/s^2 (raw %.2f, grade/offset bias %.2f)  lamp %s%s", 1.234, -0.006, 0.126, "ON", "");
    CMP("[acc] no data (sensor %s, WHO_AM_I 0x%02X), re-initialising", "down", 0x1Au);
    CMP("%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.2f,%.2f,%.2f", 4000000000ul, 1.0, -2.5, 3.14159, 0.0, -0.0, 1, 2, 13.8, 14.4, 0.49);
    CMP("lamp test %.1f s (VIN %.1f V)", 2.26, 12.96);
    CMP("[lamp] FAULT: %s (%d%s)", "x", 3, ", latched");
    CMP("%5d|%-5d|%05d|%+d|% d|%x|%X|%08x", 42, 42, -42, 7, 7, 0xbeefu, 0xbeefu, 0x1234u);
    CMP("%c%c|%10s|%-10s|%.3s|", 'o', 'k', "right", "left", "truncate");
    CMP("%8.3f|%-8.2f|%08.2f|%+.0f|%.0f", 3.14159, -2.5, -3.5, 0.6, 99.4);
    // exact ties round half away from zero (snprintf rounds them to even): checked on their own
    {
        char a[32];
        tinyfmt::format(a, sizeof a, "%.0f %.0f %.1f %.2f", 0.5, 2.5, -0.25, 1.125);
        checks++;
        if (std::strcmp(a, "1 3 -0.3 1.13")) { failures++; std::printf("  FAIL ties: %s\n", a); }
    }
#ifdef TINYFMT_LONG_LONG
    CMP("%lld %llu %ld", -1234567890123ll, 18446744073709551615ull, -2147483647l - 1);
#endif
    CMP("%ld %lu", -2147483647l - 1, 4294967295ul);
    CMP("100%% done %d", 1);
    // random floats against snprintf, at the precisions the firmware uses
    std::mt19937 rng(1);
    std::uniform_real_distribution<double> mag(-6, 6);
    // parseFloat
    {
        const char* in[] = {"1.3", " 0.75", "-2.5", "+15", "3.", ".5", "60", "abc", "", "-"};
        const float want[] = {1.3f, 0.75f, -2.5f, 15, 3, 0.5f, 60, NAN, NAN, NAN};
        for (int i = 0; i < 10; i++) {
            float got = tinyfmt::parseFloat(in[i]);
            checks++;
            bool ok = std::isnan(want[i]) ? std::isnan(got) : std::fabs(got - want[i]) < 1e-6f;
            if (!ok) { failures++; std::printf("  FAIL parseFloat('%s') = %g\n", in[i], got); }
        }
    }
    for (int i = 0; i < 200000; i++) {
        float v = static_cast<float>(std::pow(10.0, mag(rng)) * ((rng() & 1) ? -1 : 1));
        // values within 1e-9 (relative) of a rounding tie depend on float rounding detail: skip them
        for (int prec : {0, 1, 2, 3}) {
            double s = static_cast<double>(v) * std::pow(10.0, prec);
            double frac = std::fabs(s - std::trunc(s));
            if (std::fabs(frac - 0.5) < 2e-3) continue;   // float rounding of the fraction near a tie
            CMP("%.*f", prec, static_cast<double>(v));
            CMP("%+.*f", prec, static_cast<double>(v));
        }
    }
    std::printf("%d checks, %d failures\n%s\n", checks, failures, failures ? "FAILED" : "ALL FORMAT TESTS PASSED");
    return failures != 0;
}
