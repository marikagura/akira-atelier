// 灯箱上的薄绸子：网格加密到比像素还小，每一小片把自己的面积摊进像素里，斜着的地方自然就深。
// 用法: ./xray in.bin 帧 out.f32 W H 每米像素 cx cy 棍子朝哪(度) 加密 翻x 俯仰(度) [转(度)] [错开] [领口收多紧]
// 出: H*W*19 float32：0-4 右手那一幅的五档吸收、5-9 左手的、10-14 前后两幅的、15 总面积、16-17 面积加权的法线斜率、18 下摆那一道边
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef struct { float x, y, z; } V;
static inline void crw(float t, float *w) { float t2 = t * t, t3 = t2 * t; w[0] = .5f * (-t + 2 * t2 - t3); w[1] = .5f * (2 - 5 * t2 + 3 * t3); w[2] = .5f * (t + 4 * t2 - 3 * t3); w[3] = .5f * (-t2 + t3); }
#define CH 19
int main(int ac, char **av) {
  FILE *f = fopen(av[1], "rb"); int hd[4]; if (!f || fread(hd, 4, 4, f) != 4) return 1; int NF = hd[0], NR = hd[1], NT = hd[2], fr = atoi(av[2]); if (fr >= NF) fr = NF - 1;
  int W = atoi(av[4]), H = atoi(av[5]); float ppm = atof(av[6]), cx = atof(av[7]), cy = atof(av[8]); double wa = atof(av[9]) * M_PI / 180; int K = atoi(av[10]); int fx = atoi(av[11]); double tilt = atof(av[12]) * M_PI / 180, rot = ac > 13 && strcmp(av[13], "-") ? atof(av[13]) * M_PI / 180 : 1e9; float shift = ac > 14 ? atof(av[14]) : 0;
  size_t n = (size_t)NR * NT; V *g = malloc(n * sizeof(V)); fseek(f, 16 + (long)fr * n * 12, SEEK_SET); if (fread(g, 12, n, f) != n) return 1; fclose(f);
  float pinch = ac > 15 ? atof(av[15]) : 0; if (pinch > 0) { double X0 = 0, Y0 = 0; for (int j = 0; j < NT; j++) { X0 += g[j].x; Y0 += g[j].y; } X0 /= NT; Y0 /= NT; double R0 = 0; for (int j = 0; j < NT; j++) R0 += hypot(g[j].x - X0, g[j].y - Y0); R0 /= NT; float ri = .78f * R0;
    for (size_t a = 0; a < n; a++) { float dx = g[a].x - X0, dy = g[a].y - Y0, d = sqrtf(dx * dx + dy * dy); if (d >= pinch) continue; float q = (d - ri) / (pinch - ri); if (q < 0) q = 0; float k = q * q * (3 - 2 * q); float d2 = pinch * (q * (1 - k) * .92f + (d / pinch) * k); if (d2 < .0006f) d2 = .0006f; g[a].x = X0 + dx * d2 / d; g[a].y = Y0 + dy * d2 / d; } }
  V tip = g[(NR - 1) * NT]; double a0 = atan2(tip.y, fx ? -tip.x : tip.x), rz = rot < 1e8 ? rot : wa - a0; float c = cos(rz), s = sin(rz), ct = cos(tilt), st = sin(tilt);
  for (size_t a = 0; a < n; a++) { V q = g[a]; float X = fx ? -q.x : q.x, x = X * c - q.y * s, y = X * s + q.y * c, z = q.z - 1.2f; g[a] = (V){x, y * ct + z * st, z * ct - y * st}; }
  float *o = calloc((size_t)W * H * CH, 4); int T2 = NT * K; V *row0 = malloc(T2 * sizeof(V)), *row1 = malloc(T2 * sizeof(V)), *tmp = malloc(NT * sizeof(V)); float (*tw)[4] = malloc(K * sizeof(*tw)); for (int k = 0; k < K; k++) crw(k / (float)K, tw[k]);
  int R2 = (NR - 1) * K; float *sw = malloc(T2 * 4), *sl = malloc(T2 * 4); for (int j = 0; j < T2; j++) { float c_ = cosf(2 * (float)M_PI * (j / (float)T2 - shift)), q = c_ > 0 ? c_ : 0, l = c_ < 0 ? -c_ : 0; q = fminf(1, q * 1.15f); l = fminf(1, l * 1.15f); sw[j] = q * q * (3 - 2 * q); sl[j] = l * l * (3 - 2 * l); }
  for (int i = 0; i <= R2; i++) { int b = i / K, m = i % K; if (b > NR - 2) { b = NR - 2; m = K; } float w[4]; crw(m / (float)K, w); V *A = g + (size_t)(b ? b - 1 : 0) * NT, *B = g + (size_t)b * NT, *C = g + (size_t)(b + 1) * NT, *D = g + (size_t)(b + 2 < NR ? b + 2 : NR - 1) * NT;
    for (int j = 0; j < NT; j++) tmp[j] = (V){A[j].x * w[0] + B[j].x * w[1] + C[j].x * w[2] + D[j].x * w[3], A[j].y * w[0] + B[j].y * w[1] + C[j].y * w[2] + D[j].y * w[3], A[j].z * w[0] + B[j].z * w[1] + C[j].z * w[2] + D[j].z * w[3]};
    for (int j = 0; j < NT; j++) { V p = tmp[(j + NT - 1) % NT], q = tmp[j], r = tmp[(j + 1) % NT], u = tmp[(j + 2) % NT]; for (int k = 0; k < K; k++) { float *v = tw[k]; row1[j * K + k] = (V){p.x * v[0] + q.x * v[1] + r.x * v[2] + u.x * v[3], p.y * v[0] + q.y * v[1] + r.y * v[2] + u.y * v[3], p.z * v[0] + q.z * v[1] + r.z * v[2] + u.z * v[3]}; } }
    if (i) { float sR = (i - .5f) / R2, uu = sR * 4; int m0 = uu; if (m0 > 3) m0 = 3; float fr_ = uu - m0; float hem = i > R2 - (int)(K * .42f) ? 1 : 0; float fade = 1; if (pinch > 0) { float q = sR / .13f; if (q < 1) fade = .30f + .70f * q * q * (3 - 2 * q); }
      for (int j = 0; j < T2; j++) { int j1 = j + 1 == T2 ? 0 : j + 1; V a = row0[j], b_ = row1[j], c_ = row1[j1], d = row0[j1]; float ux = c_.x - a.x, uy = c_.y - a.y, uz = c_.z - a.z, vx = d.x - b_.x, vy = d.y - b_.y, vz = d.z - b_.z; float nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; float ar = .5f * sqrtf(nx * nx + ny * ny + nz * nz) * ppm * ppm; if (ar <= 0) continue;
        float X = W * .5f + ((a.x + b_.x + c_.x + d.x) * .25f - cx) * ppm - .5f, Y = H * .5f - ((a.y + b_.y + c_.y + d.y) * .25f - cy) * ppm - .5f; int xi = floorf(X), yi = floorf(Y); if (xi < 0 || yi < 0 || xi >= W - 1 || yi >= H - 1) continue; float fx_ = X - xi, fy = Y - yi; float inv = .5f * ppm * ppm / ar; float sg = nz < 0 ? -1 : 1;
        float ww[4] = {(1 - fx_) * (1 - fy), fx_ * (1 - fy), (1 - fx_) * fy, fx_ * fy}; size_t pp[4] = {(size_t)yi * W + xi, (size_t)yi * W + xi + 1, (size_t)(yi + 1) * W + xi, (size_t)(yi + 1) * W + xi + 1};
        for (int k = 0; k < 4; k++) { float q = ww[k] * ar * fade; float *z = o + pp[k] * CH; float qr = q * sw[j], ql = q * sl[j], qm = q - qr - ql; float e0 = 1 - fr_, e1 = fr_;
          z[m0] += qr * e0; z[m0 + 1] += qr * e1; z[5 + m0] += ql * e0; z[6 + m0] += ql * e1; z[10 + m0] += qm * e0; z[11 + m0] += qm * e1;
          z[15] += q; z[16] += q * nx * inv * sg; z[17] += q * ny * inv * sg; z[18] += q * hem; } } }
    V *t = row0; row0 = row1; row1 = t; }
  f = fopen(av[3], "wb"); fwrite(o, 4, (size_t)W * H * CH, f); fclose(f); return 0; }
