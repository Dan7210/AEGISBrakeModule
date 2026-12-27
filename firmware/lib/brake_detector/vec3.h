// Minimal 3-vector maths used by the brake detector (no Arduino dependencies,
// so the detector can be unit-tested on a PC).
#pragma once
#include <cmath>

namespace aegis {

struct Vec3 {
    float x = 0, y = 0, z = 0;
    Vec3() = default;
    Vec3(float x_, float y_, float z_) : x(x_), y(y_), z(z_) {}
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    Vec3 operator/(float s) const { return {x / s, y / s, z / s}; }
    Vec3& operator+=(const Vec3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    Vec3& operator-=(const Vec3& o) { x -= o.x; y -= o.y; z -= o.z; return *this; }
    Vec3& operator*=(float s) { x *= s; y *= s; z *= s; return *this; }
};

inline float dot(const Vec3& a, const Vec3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float norm(const Vec3& a) { return std::sqrt(dot(a, a)); }
inline Vec3 normalized(const Vec3& a, const Vec3& fallback = Vec3(0, 0, 1)) {
    float n = norm(a);
    return n > 1e-6f ? a / n : fallback;
}
// Component of v perpendicular to unit vector u.
inline Vec3 reject(const Vec3& v, const Vec3& u) { return v - u * dot(v, u); }
// Angle between two vectors, degrees.
inline float angleDeg(const Vec3& a, const Vec3& b) {
    float c = dot(normalized(a), normalized(b));
    c = c > 1.f ? 1.f : (c < -1.f ? -1.f : c);
    return std::acos(c) * 57.2957795f;
}

}  // namespace aegis
