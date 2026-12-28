// 一件蛇舞的绸袍：极坐标网格的布，领口钉在身上，左右两条钉在两根棍子上，棍子照参数抡；风阻按每一小片的法向算。
// 小步长 XPBD：每小步每条约束解一遍。自己跟自己相撞用空间散列。
// 用法: ./silk 出.bin key=value ...   出：头 4 个 int32（帧数 NR NT 0），之后每帧 NR*NT*3 个 float32
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V norm(V a) { float l = len(a); return l > 1e-12f ? mul(a, 1 / l) : v(0, 0, 1); }

static struct { const char *k; double v; } P[] = {
  {"nr", 96}, {"nt", 840}, {"r0", .09}, {"R", 1.42}, {"Rs", .62}, {"full", 1.42}, {"gather", .10},
  {"fps", 30}, {"sub", 28}, {"T", 5.0}, {"t0", 1.6}, {"seed", 1},
  {"rho", .055}, {"air", 1.2}, {"cn", 1.15}, {"ct", .03}, {"g", 9.8}, {"damp", .06},
  {"cshear", .6}, {"cbend", 3.0}, {"h", .013}, {"self", 1},
  {"arm", .56}, {"rhand", .80}, {"wand", .86},
  {"w", 5.2}, {"a0", .35}, {"a1", .9}, {"pa", 0}, {"e0", .25}, {"e1", .95}, {"pe", 0}, {"e2", 0}, {"pe2", 0},
  {"lag", 0}, {"mir", 1}, {"yaw", 0}, {"yaw0", 0}, {"lead", .06}, {"wx", 0}, {"wy", 0}, {"wz", 0}, {"bob", .03},
  {"hr", .115}, {"br", .125}, {"wstop", 99}, {"foldn", 26}, {NULL, 0}};
static double G(const char *k) { for (int i = 0; P[i].k; i++) if (!strcmp(P[i].k, k)) return P[i].v; fprintf(stderr, "没有这个参数 %s\n", k); exit(1); }
static void S(const char *k, double x) { for (int i = 0; P[i].k; i++) if (!strcmp(P[i].k, k)) { P[i].v = x; return; } fprintf(stderr, "没有这个参数 %s\n", k); exit(1); }

static int NR, NT, N;
#define ID(i, j) ((i) * NT + (j))
static V *x, *p, *u; static float *w, *m; static unsigned char *pin;
static float *Lr, *Lc, *Ls, *Lb, *rr;   // 静长：径向、圈向、斜、弯
static unsigned rs; static float rnd(void) { rs = rs * 1664525u + 1013904223u; return (rs >> 8) / 16777216.f; }

static double ease(double t, double a) { double q = t / a; if (q <= 0) return 0; if (q >= 1) return 1; return q * q * (3 - 2 * q); }
static double ph(double t) { // 从静止起，慢慢转到匀速
  double a = .7; double q = t < 0 ? 0 : t; double base = q < a ? q * q / (2 * a) : q - a / 2; double st = G("wstop"); if (base > st) base = st; return base; }
static double Pw, Pa0, Pa1, Ppa, Pe0, Pe1, Ppe, Pe2, Ppe2, Plag, Pmir, Pyaw, Pyaw0, Parm, Prh, Pwand, Plead, Pbob, Pr0;
static V dir(int side, double t) {
  double s = ph(t) * Pw - (side < 0 ? Plag : 0), k = ease(t, .5);
  double al = Pa0 + Pa1 * cos(s + Ppa) * k, el = Pe0 * k - .9 * (1 - k) + (Pe1 * sin(s + Ppe) + Pe2 * sin(2 * s + Ppe2)) * k;
  if (el > 1.45) el = 1.45; if (el < -1.35) el = -1.35;
  double sx = side; (void)Pmir;
  return v(sx * cos(el) * cos(al), -cos(el) * sin(al), sin(el)); }
static V yaw(V a, double t) { double q = Pyaw0 + Pyaw * ph(t); float c = cos(q), s = sin(q); return v(a.x * c - a.y * s, a.x * s + a.y * c, a.z); }
static V neck(double t) { return v(0, 0, 1.46 + Pbob * sin(ph(t) * Pw)); }
static void wandpt(int side, double t, double r, V *out) {
  V sh = add(neck(t), yaw(v(side * .17f, 0, -.07f), t)); V d = yaw(dir(side, t), t), e = yaw(dir(side, t + Plead), t + Plead);
  V hand = add(sh, mul(d, Parm)); *out = add(hand, mul(e, r - Prh)); }

static inline void link(int a, int b, float L, float al, int push) {
  float wa = w[a], wb = w[b], W = wa + wb; if (W == 0) return;
  V d = sub(p[a], p[b]); float l = len(d); if (l < 1e-9f) return; float C = l - L; if (push && C > 0) return;
  float s = C / (W + al) / l; p[a] = sub(p[a], mul(d, wa * s)); p[b] = add(p[b], mul(d, wb * s)); }

static int *head, *nxt, HS;
static inline unsigned hh(int a, int b, int c) { return ((unsigned)a * 73856093u ^ (unsigned)b * 19349663u ^ (unsigned)c * 83492791u) % (unsigned)HS; }
static void selfcol(float h) {
  float ih = 1 / h; memset(head, 255, HS * sizeof(int));
  for (int a = 0; a < N; a++) { unsigned q = hh(floorf(p[a].x * ih), floorf(p[a].y * ih), floorf(p[a].z * ih)); nxt[a] = head[q]; head[q] = a; }
  float h2 = h * h;
  for (int a = 0; a < N; a++) { int ia = a / NT, ja = a % NT; if (ia < 6) continue; int cx = floorf(p[a].x * ih), cy = floorf(p[a].y * ih), cz = floorf(p[a].z * ih);
    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++)
      for (int b = head[hh(cx + dx, cy + dy, cz + dz)]; b >= 0; b = nxt[b]) { if (b <= a) continue;
        V d = sub(p[a], p[b]); float l2 = dot(d, d); if (l2 >= h2 || l2 < 1e-14f) continue;
        int ib = b / NT, jb = b % NT, dj = abs(ja - jb); if (dj > NT / 2) dj = NT - dj; if (ib < 6) continue;
        float rest = abs(ia - ib) * Lr[ja] + dj * Lc[a]; if (rest < 2.2f * h) continue;
        float W = w[a] + w[b]; if (W == 0) continue; float l = sqrtf(l2), s = .5f * (h - l) / l; V c = mul(d, s);
        V va = sub(p[a], x[a]), vb = sub(p[b], x[b]); V rel = sub(va, vb); c = sub(c, mul(rel, .06f));
        p[a] = add(p[a], mul(c, w[a] / W * 1.f)); p[b] = sub(p[b], mul(c, w[b] / W * 1.f)); } } }

static void capsule(V *q, V a, V b, float r) { V ab = sub(b, a), ap = sub(*q, a); float t = dot(ap, ab) / dot(ab, ab); t = t < 0 ? 0 : t > 1 ? 1 : t; V c = add(a, mul(ab, t)), d = sub(*q, c); float l = len(d); if (l < r && l > 1e-6f) *q = add(c, mul(d, r / l)); }

int main(int ac, char **av) {
  for (int i = 2; i < ac; i++) { char *e = strchr(av[i], '='); if (!e) continue; *e = 0; S(av[i], atof(e + 1)); }
  NR = G("nr"); NT = G("nt"); N = NR * NT; rs = (unsigned)G("seed") * 7919u + 13;
  Pw = G("w"); Pa0 = G("a0"); Pa1 = G("a1"); Ppa = G("pa"); Pe0 = G("e0"); Pe1 = G("e1"); Ppe = G("pe"); Pe2 = G("e2"); Ppe2 = G("pe2"); Plag = G("lag"); Pmir = G("mir"); Pyaw = G("yaw"); Pyaw0 = G("yaw0");
  Parm = G("arm"); Prh = G("rhand"); Pwand = G("wand"); Plead = G("lead"); Pbob = G("bob"); Pr0 = G("r0");
  x = calloc(N, sizeof(V)); p = calloc(N, sizeof(V)); u = calloc(N, sizeof(V)); w = calloc(N, 4); m = calloc(N, 4); pin = calloc(N, 1);
  Lr = calloc(NT, 4); Lc = calloc(N, 4); rr = calloc(N, 4); HS = N * 2 + 1; head = malloc(HS * 4); nxt = malloc(N * 4);
  double R = G("R"), Rs = G("Rs"), r0 = Pr0, full = G("full"), gat = G("gather"), rho = G("rho"); int fn = G("foldn");
  for (int j = 0; j < NT; j++) { double th = 2 * M_PI * j / NT, c = cos(th); double Rt = R + Rs * pow(fabs(c), 3.); Lr[j] = (Rt - r0) / (NR - 1); }
  float ph1 = rnd() * 6.28f, ph2 = rnd() * 6.28f, ph3 = rnd() * 6.28f;
  for (int i = 0; i < NR; i++) for (int j = 0; j < NT; j++) { double r = r0 + Lr[j] * i, th = 2 * M_PI * j / NT; int a = ID(i, j); rr[a] = r;
      double ring = 2 * M_PI * (r * full + gat); Lc[a] = ring / NT; double be = .95 - .55 * fabs(cos(th)); double ro = i ? r * cos(be) : r0 * .95; if (ro < r0 * .95) ro = r0 * .95;
      double ex = ring / (2 * M_PI * ro); if (ex < 1) ex = 1; double k = fn / ro, am = 2 / k * sqrt(ex - 1); if (am > .10) am = .10; if (i == 0) am = .012;
      double f = sin(fn * th + .9 * sin(3 * th + ph1) + .5 * sin(7 * th + ph2)) + .35 * sin(1.7 * fn * th + ph3); double q = am * f; 
      double er = ro + q * sin(be), ez = 1.46 - r * sin(be) + q * cos(be); x[a] = v(er * cos(th), -er * sin(th), ez); if (x[a].z < .02) x[a].z = .02; }
  for (int i = 0; i < NR; i++) for (int j = 0; j < NT; j++) m[ID(i, j)] = Lr[j] * Lc[ID(i, j)] * rho * (i == 0 || i == NR - 1 ? .5 : 1) + 2e-7;
  int jw[2] = {0, NT / 2};
  for (int a = 0; a < N; a++) w[a] = 1 / m[a];
  for (int j = 0; j < NT; j++) { w[ID(0, j)] = 0; pin[ID(0, j)] = 1; }
  for (int s = 0; s < 2; s++) for (int d = -1; d <= 1; d++) for (int i = 0; i < NR; i++) { int j = (jw[s] + d + NT) % NT, a = ID(i, j); if (rr[a] >= Prh && rr[a] <= Prh + Pwand) { w[a] = 0; pin[a] = 2 + s; } }
  double fps = G("fps"); int sb = G("sub"); double dt = 1 / fps / sb, T = G("T"), t0 = G("t0"); float idt2 = 1 / (dt * dt);
  float csh = G("cshear") * idt2, cbe = G("cbend") * idt2, h = G("h"), air = G("air"), cn = G("cn"), ct = G("ct"), gz = G("g"), dmp = exp(-G("damp") * dt * 10);
  int doself = G("self"); float hr = G("hr"), br = G("br"); V wind = v(G("wx"), G("wy"), G("wz")); V *f = calloc(N, sizeof(V)); int nf = 0, NF = (int)round((T - t0) * fps);
  FILE *o = fopen(av[1], "wb"); int hd[4] = {NF, NR, NT, 0}; fwrite(hd, 4, 4, o);
  V *neck0 = malloc(NT * sizeof(V)); for (int j = 0; j < NT; j++) neck0[j] = sub(x[ID(0, j)], v(0, 0, 1.46f));
  // 先把棍子那两条线从初始位置移过去
  for (long n = 0; nf < NF; n++) { double t = n * dt;
    // 风阻：每一小片按法向的相对速度，半隐式
    memset(f, 0, N * sizeof(V));
    for (int i = 0; i < NR - 1; i++) for (int j = 0; j < NT; j++) { int j1 = j + 1 == NT ? 0 : j + 1, a = ID(i, j), b = ID(i + 1, j), c = ID(i + 1, j1), d = ID(i, j1);
        V n_ = cross(sub(x[c], x[a]), sub(x[d], x[b])); float A2 = len(n_); if (A2 < 1e-12f) continue; n_ = mul(n_, 1 / A2); float A = .5f * A2;
        V vq = mul(add(add(u[a], u[b]), add(u[c], u[d])), .25f), rel = sub(wind, vq); float vn = dot(rel, n_); V vt = sub(rel, mul(n_, vn));
        float M = (m[a] + m[b] + m[c] + m[d]) * .25f * 1.f; float kn = .5f * air * cn * A * fabsf(vn) * dt / M; float dv = vn * kn / (1 + kn); float kt = .5f * air * ct * A * len(vt) * dt / M; V dt_ = mul(vt, kt / (1 + kt));
        V q = add(mul(n_, dv), dt_); q = mul(q, .25f); f[a] = add(f[a], q); f[b] = add(f[b], q); f[c] = add(f[c], q); f[d] = add(f[d], q); }
    for (int a = 0; a < N; a++) if (w[a] > 0) { u[a] = add(u[a], f[a]); u[a].z -= gz * dt; u[a] = mul(u[a], dmp); p[a] = add(x[a], mul(u[a], dt)); }
    double t1 = t + dt; V nk = neck(t1);
    for (int j = 0; j < NT; j++) p[ID(0, j)] = add(nk, yaw(neck0[j], t1));
    double kin = ease(t1, .25);
    for (int s = 0; s < 2; s++) for (int d = -1; d <= 1; d++) for (int i = 0; i < NR; i++) { int j = (jw[s] + d + NT) % NT, a = ID(i, j); if (pin[a] < 2) continue; V q; wandpt(s ? -1 : 1, t1, rr[a], &q); q.y += d * .004f; p[a] = kin >= 1 ? q : add(x[a], mul(sub(q, x[a]), .02f + .98f * (float)(kin * kin * kin))); }
    // 约束：来回扫，免得偏向一头
    int fl = n & 1;
    for (int q = 0; q < NR - 1; q++) { int i = fl ? NR - 2 - q : q; for (int j = 0; j < NT; j++) link(ID(i, j), ID(i + 1, j), Lr[j], 0, 0); }
    for (int q = 1; q < NR; q++) { int i = fl ? NR - q : q; for (int z = 0; z < 2; z++) for (int j = z; j < NT; j += 2) { int j1 = j + 1 == NT ? 0 : j + 1; link(ID(i, j), ID(i, j1), Lc[ID(i, j)], 0, 0); } }
    for (int i = 0; i < NR - 1; i++) for (int j = 0; j < NT; j++) { int j1 = j + 1 == NT ? 0 : j + 1; float lc = .5f * (Lc[ID(i, j)] + Lc[ID(i + 1, j)]), L = sqrtf(lc * lc + Lr[j] * Lr[j]); link(ID(i, j), ID(i + 1, j1), L, csh, 0); link(ID(i + 1, j), ID(i, j1), L, csh, 0); }
    for (int i = 0; i < NR - 3; i++) for (int j = 0; j < NT; j++) link(ID(i, j), ID(i + 3, j), 3 * Lr[j], cbe, 1);
    for (int i = 1; i < NR; i++) for (int j = 0; j < NT; j++) { int j3 = (j + 3) % NT; link(ID(i, j), ID(i, j3), 3 * Lc[ID(i, j)], cbe, 1); }
    if (doself && (n % 2 == 0)) selfcol(h);
    V b0 = v(0, 0, .95f), b1 = v(0, 0, 1.36f), hd0 = add(nk, v(0, 0, .15f)), l0 = v(.08f, 0, .05f), l1 = v(.07f, 0, .9f), k0 = v(-.08f, 0, .05f), k1 = v(-.07f, 0, .9f);
    for (int a = 0; a < N; a++) { if (w[a] == 0) continue; if (p[a].z < .012f) { p[a].z = .012f; p[a].x += (x[a].x - p[a].x) * .3f; p[a].y += (x[a].y - p[a].y) * .3f; }
      if (fabsf(p[a].x) < .3f && fabsf(p[a].y) < .3f) { if (br > 0) { capsule(&p[a], b0, b1, br); capsule(&p[a], l0, l1, br * .56f); capsule(&p[a], k0, k1, br * .56f); } if (hr > 0) { V d = sub(p[a], hd0); float l = len(d); if (l < hr && l > 1e-5f) p[a] = add(hd0, mul(d, hr / l)); } } }
    for (int a = 0; a < N; a++) { u[a] = mul(sub(p[a], x[a]), 1 / dt); float l = len(u[a]); if (l > 25) u[a] = mul(u[a], 25 / l); x[a] = p[a]; }
    if (t1 >= t0 + nf / fps) { fwrite(x, sizeof(V), N, o); nf++; }
  }
  fclose(o); return 0; }
