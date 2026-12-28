// Small printf-style formatter with float support, for the console.
//
// newlib-nano's printf only formats floats when _printf_float is linked in, which costs about
// 17 KB of the CH32X035's 62 KB of flash. This formatter handles what the firmware uses:
//   %d %i %u %x %X %s %c %% and %f, with the flags - + 0 and space, a width, a precision
//   (for %f and as a maximum length for %s) and the l / ll length modifiers. %lld / %llu print
// the low 32 bits unless TINYFMT_LONG_LONG is defined.
// %f works in float (precision up to 6), rounds half away from zero, and prints values of 1e9 or
// more as "ovf". parseFloat() reads a plain decimal number. Pure C++, no Arduino:
// test_host/fmt_test.cpp checks it against the C library's snprintf.
#pragma once
#include <stdarg.h>
#include <stddef.h>

namespace tinyfmt {

// Like vsnprintf: writes at most size-1 characters plus a terminating NUL and returns the
// length the full output would have had.
int vformat(char* buf, size_t size, const char* fmt, va_list ap);
int format(char* buf, size_t size, const char* fmt, ...) __attribute__((format(printf, 3, 4)));

// Parses [+-]digits[.digits] after optional spaces (no exponent). Returns NAN if there are no digits.
// Replaces strtod/atof, which cost about 5 KB of flash.
float parseFloat(const char* s);

}  // namespace tinyfmt
