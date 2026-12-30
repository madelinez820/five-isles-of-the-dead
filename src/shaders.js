// Every surface on the island is lit the same way: nine numbers for the sky, nine for what this point
// can see of it, plus one low sun. Changing the world means changing the uniforms, nothing else.
export const LIGHT = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DArray;
uniform vec3 uSh[9]; uniform vec3 uSunDir, uSunCol, uFogCol, uCam; uniform mat4 uShadowM; uniform highp sampler2D uShadow; uniform sampler2D uSky;
uniform float uGrey, uTime, uFlip, uFogK; uniform vec4 uClip; uniform vec4 uGlow[3]; uniform vec3 uGlowCol[3];
const float PI = 3.14159265;
float h12(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 e = vec2(37., 17.); vec2 a = i.xy + e * i.z;
  return mix(mix(mix(h12(a),h12(a+vec2(1,0)),f.x),mix(h12(a+vec2(0,1)),h12(a+vec2(1,1)),f.x),f.y), mix(mix(h12(a+e),h12(a+e+vec2(1,0)),f.x),mix(h12(a+e+vec2(0,1)),h12(a+e+vec2(1,1)),f.x),f.y), f.z); }
float fbm(vec3 p){ return vnoise(p)*.5 + vnoise(p*2.03+7.)*.27 + vnoise(p*4.1+3.)*.15 + vnoise(p*8.3)*.08; }
vec2 skyUv(vec3 d){ return vec2(atan(d.x, -d.z) / (2.*PI) + .5, asin(clamp(d.y, 0., 1.)) / (PI*.5)); }
vec3 sky(vec3 d){ d = normalize(d); vec2 u = skyUv(d); vec2 dx = dFdx(u), dy = dFdy(u); if (abs(dx.x) > .5) dx.x = 0.; if (abs(dy.x) > .5) dy.x = 0.; vec3 c = textureGrad(uSky, u, dx, dy).rgb; return c*c; }
vec3 skyLod(vec3 d, float l){ vec3 c = textureLod(uSky, skyUv(normalize(d)), l).rgb; return c*c; }
vec3 irradiance(vec3 n){ // open sky, for the fine normals only
  return uSh[0]*.282095 + (uSh[1]*n.y + uSh[2]*n.z + uSh[3]*n.x)*.325735 + (uSh[4]*n.x*n.y + uSh[5]*n.y*n.z + uSh[7]*n.x*n.z)*.273137 + uSh[6]*.078848*(3.*n.z*n.z-1.) + uSh[8]*.136569*(n.x*n.x-n.y*n.y); }
vec3 skylight(vec4 a, vec4 b, float c){ return max(vec3(0.), uSh[0]*a.x + uSh[1]*a.y + uSh[2]*a.z + uSh[3]*a.w + uSh[4]*b.x + uSh[5]*b.y + uSh[6]*b.z + uSh[7]*b.w + uSh[8]*c); }
uniform float uLite;
float sunlit(vec3 w, vec3 n, float soft){
  vec4 s = uShadowM * vec4(w + n * .09, 1.); vec3 q = s.xyz * .5 + .5; if (q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1.) return 1.;
  float a = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.283, r = 0.; int many = uLite > .5 ? 6 : 18; for (int i = 0; i < many; i++){ float t = (float(i) + .5) / float(many); vec2 o = vec2(cos(a), sin(a)) * sqrt(t) * soft; a += 2.39996; r += smoothstep(-.0011, -.0003, texture(uShadow, q.xy + o).r - q.z); } return r / float(many); }
vec3 doorlight(vec3 w, vec3 n){ // the next painting's daylight, spilling out of its door
  vec3 s = vec3(0.); for (int i = 0; i < 3; i++){ vec3 d = uGlow[i].xyz - w; float l2 = dot(d, d); s += uGlowCol[i] * max(0., dot(n, d) / sqrt(l2)) * uGlow[i].w / (l2 + 2.5); } return s; }
vec3 air(vec3 c, vec3 w){ float d = length(w - uCam); float f = 1. - exp(-d * uFogK * exp(-max(w.y, 0.) * .035)); return mix(c, uFogCol, f); }
vec3 plate(vec3 c){ // the lost painting: silver on glass
  if (uGrey < .5) return c; float g = dot(c, vec3(.32, .56, .12)); g = pow(max(g, 0.) * 1.12, 1.16); return vec3(g); }
void cut(vec3 w){ if (w.y * uFlip < -.04 * step(.5, abs(uFlip))) discard; if (dot(uClip.xyz, w) < uClip.w) discard; }
`

export const rockVert = /* glsl */`
uniform vec3 uLo, uSize; in vec3 aNor; in vec4 aWay, aMix, aLa, aLb, aLc; out vec3 vW, vN; out vec4 vWay, vLa, vLb; out vec4 vMix;
void main(){ vW = uLo + position * uSize; vN = aNor; vWay = aWay; vMix = vec4(aMix.xyz, aLc.x); vLa = aLa; vLb = aLb; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`

export const rockFrag = LIGHT + /* glsl */`
uniform sampler2DArray uCol, uNor; uniform vec3 uTint, uStainA, uStainB; uniform vec4 uRock; uniform float uLs;
in vec3 vW, vN; in vec4 vWay, vMix, vLa, vLb; out vec4 o;
vec3 C, D; float AO;
void lay(float layer, vec2 uv, vec2 dx, vec2 dy, float w, int axis){ // one scan from one side
  vec3 c = textureGrad(uCol, vec3(uv, layer), dx, dy).rgb; C += c * w; vec3 n = textureGrad(uNor, vec3(uv, layer), dx, dy).rgb; vec2 t = (n.rg * 2. - 1.); AO += n.b * w;
  D += w * (axis == 0 ? vec3(0., t.y, t.x) : axis == 1 ? vec3(t.x, 0., -t.y) : vec3(t.x, t.y, 0.)); }
void tri(float layer, float m, float metres, vec3 way, vec3 s){ if (m < .02) return; vec3 p = vW / metres, dx = dFdx(p), dy = dFdy(p);
  if (way.x > .02) lay(layer, p.zy, dx.zy, dy.zy, m * way.x, 0); if (way.y > .02) lay(layer, p.xz, dx.xz, dy.xz, m * way.y, 1); if (way.z > .02) lay(layer, p.xy, dx.xy, dy.xy, m * way.z, 2); }
void main(){ cut(vW); vec3 n = normalize(vN); vec3 way = max(vWay.xyz, 0.); way = pow(way, vec3(3.)); { vec3 g = abs(normalize(cross(dFdx(vW), dFdy(vW)))); way = way * smoothstep(.12, .45, g) + .02 * g * g * g; }  // never stretch a scan along a face it cannot see
  way /= way.x + way.y + way.z + 1e-4; float mat = vWay.w * 2.55;
  C = D = vec3(0.); AO = 0.; float built = step(.5, mat), plaster = smoothstep(1.4, 1.6, mat);
  float trod = 0.; float floorish = (1. - built) * smoothstep(.75, .95, n.y) * smoothstep(3.2, 2.2, vW.y) * step(vW.z, -34.);
  if (built > .5) { float worn = (1. - plaster) * smoothstep(.5, .9, n.y); tri(3., (1. - plaster) * (1. - .8 * worn), 2.2, way, n); tri(0., .8 * worn, 4.6, way, n); tri(4., plaster, 3.1, way, n); }
  else { // a worn path from the steps to the doors
    float e = fbm(vec3(vW.xz * .9, 4.)) + .5 * fbm(vec3(vW.xz * 3.1, 9.)), pd = min(max(abs(vW.x + 1.) - 1.35, vW.z + 35.), min(max(abs(vW.z + 46.) - .95, vW.x + 1.), max(abs(vW.z + 37.4) - 1., max(-1. - vW.x, vW.x - 15.)))); trod = floorish * smoothstep(.62, .30, pd * .55 + e * .75);
    if (trod > .02) { tri(6., trod, 2.8, way, n); } tri(5., floorish * (1. - trod), 3.15, way, n); vec3 m = vMix.xyz * (1. - floorish); tri(0., m.x, 12.66, way, n); tri(1., m.y, 20., way, n); tri(2., m.z, 5.75, way, n);
    // close up, a second, smaller scan keeps the rock sharp
    float near = mix(.55, 1., smoothstep(16., 4., length(vW - uCam))) * smoothstep(70., 40., length(vW - uCam)) * (1. - floorish) * (1. - uLite); if (near > .01) { vec3 c0 = C, d0 = D; float a0 = AO; C = D = vec3(0.); AO = 0.; tri(3., 1., 1.7, way, n); float l = dot(C, vec3(.33)); C = c0 * mix(1., clamp(l / .36, .4, 1.7), near * .7); D = d0 + D * near * .8; AO = a0 * mix(1., AO, near); } }
  vec3 a = C * C; float l = dot(a, vec3(.3, .55, .15)); if (built < .5) { a *= pow(max(l, .012) / .17, -.16); l = dot(a, vec3(.3, .55, .15)); }
  if (built < .5 && floorish < .99) { // stains: water running down the rock for a thousand years
    a = mix(vec3(l), a, uRock.x) * uTint; vec3 wob = vW + 1.6 * (fbm(vW * .33) - .5) + .5 * (fbm(vW * 1.4 + 9.) - .5); float bite = (clamp(l / .16, .3, 2.) - 1.) * .07; float run = fbm(vec3(wob.x * .42, wob.y * .075, wob.z * .42)) + bite; float run2 = fbm(vec3(wob.x * .6 + 40., wob.y * .10, wob.z * .6)) - bite; float up = smoothstep(.75, .4, n.y);
    a = mix(a, uStainA * (.35 + 1.5 * l), uRock.y * smoothstep(.50, .66, run) * up); a = mix(a, uStainB * (.35 + 1.5 * l), uRock.z * smoothstep(.52, .64, run2) * up);
    { // cracks: long joints down the face, shorter ones across it
      vec3 q = vW * vec3(.55, .16, .55) + 1.1 * vec3(fbm(vW * .5), fbm(vW * .5 + 7.), fbm(vW * .5 + 19.)); vec3 q2 = vW * vec3(.13, .62, .13) + .9 * fbm(vW * .37 + 3.);
      float w = fwidth(q.x) + fwidth(q.z) + .012, c1 = abs(vnoise(q * 1.3) - .5), c2 = abs(vnoise(q2 * 1.2 + 11.) - .5); float brk = smoothstep(.42, .62, fbm(vW * .8 + 31.));
      float ck = max(smoothstep(w + .010, .0, c1), .8 * smoothstep(w + .008, .0, c2)) * brk * up; a *= 1. - .62 * ck; }
    float low = smoothstep(1.9 + run * 1.4, .3, vW.y); a = mix(a, vec3(.23, .19, .05) * (.4 + 1.8 * l), low * .55 * (1. - floorish)); a *= mix(1., .32, smoothstep(.55 + .3 * run2, .08, vW.y)); }
  else if (built > .5) { float dirt = fbm(vec3(vW.xz * 1.3, vW.y * .35)); a = plaster > .5 ? mix(vec3(.66, .64, .58), vec3(.66, .64, .58) * l * 11., .4) * mix(1., .45, smoothstep(.5, .75, dirt)) : a * .95 * mix(vec3(1.), uTint, .5) * mix(1., .5, smoothstep(.45, .75, dirt)); a *= mix(1., .3, smoothstep(.7 + .3 * dirt, .1, vW.y)); }
  else a *= mix(vec3(.62, .55, .47), vec3(1.05, 1.0, .92), trod);
  vec3 nn = normalize(n + (D - n * dot(D, n)) * (built > .5 ? .8 : 1.35)); vec3 e = irradiance(nn) / max(irradiance(n), vec3(1e-3)); e = clamp(e, .35, 2.2);
  vec3 light = max(skylight(vLa * uLs, vLb * uLs, vMix.w * uLs), irradiance(vec3(0., 1., 0.)) * .055) * e; float s = max(0., dot(nn, uSunDir)) * smoothstep(-.05, .15, dot(n, uSunDir)); if (s > 0.) light += uSunCol * s * sunlit(vW, n, .0035);
  light += doorlight(vW, nn); vec3 c = a * light * mix(1., AO, .85);
  float wet = smoothstep(.9, .05, vW.y) * step(vW.z + 200., 500.); vec3 v = normalize(uCam - vW); float f = .04 + .5 * pow(1. - max(dot(nn, v), 0.), 5.); c += wet * f * skyLod(reflect(-v, nn) + vec3(0, .15, 0), 4.) * .8;
  o = vec4(plate(air(c, vW)), 1.); }`

export const leafVert = /* glsl */`
uniform float uTime, uSway; in vec4 aP, aN; in vec4 aA, aB; in float aC; out vec2 vUv; out vec3 vW, vN; out vec4 vA, vB; out vec3 vK;
float r1(float x){ return fract(sin(x * 91.345) * 47453.5453); }
void main(){ float id = float(gl_InstanceID); vec3 n = aN.xyz; float q = r1(id), q2 = r1(id + 7.3); float s = aP.w;
  vec3 up = normalize(vec3(0, 1, 0) + n * (.10 + .16 * q) + (vec3(q2, r1(id + 3.1), r1(id + 5.7)) - .5) * .30); vec3 out_ = normalize(mix(n, vec3(cos(q * 6.283), 0, sin(q * 6.283)), .45)); vec3 side = normalize(cross(up, out_)); vec3 f = cross(side, up);
  vec2 g = position.xy; float t = g.y + .5; vec3 p = aP.xyz + side * g.x * 1.75 * s * (q2 > .5 ? 1. : -1.) + up * (t * 1.75 - .7) * s + f * (.22 * t * t - .18 * g.x * g.x * 4.) * s;
  float w = p.y * .035; float a = sin(uTime * .55 + p.x * .12 + p.z * .09) + .5 * sin(uTime * 1.3 + p.y * .2 + p.x * .3); p.xz += vec2(.9, .4) * a * w * w * .16 * uSway; p += side * sin(uTime * 2.1 + id) * .02 * t * uSway;
  vUv = vec2((g.x + .5 + floor(q * 4.)) / 4., t); vW = p; vN = normalize(n + f * .25 + side * g.x * 1.1 * (q2 > .5 ? 1. : -1.)); vA = aA; vB = aB; vK = vec3(aC, aN.w, r1(id + 11.7)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`
export const leafFrag = LIGHT + /* glsl */`
uniform sampler2D uSpray; uniform float uLs; uniform vec3 uLeaf; in vec2 vUv; in vec3 vW, vN; in vec4 vA, vB; in vec3 vK; out vec4 o;
void main(){ cut(vW); if (length(vW - uCam) < .7 + 1.5 * h12(gl_FragCoord.xy)) discard; vec4 t = texture(uSpray, vUv); vec2 ts = vec2(textureSize(uSpray, 0)); vec2 dx = dFdx(vUv) * ts, dy = dFdy(vUv) * ts; float lod = max(0., .5 * log2(max(dot(dx, dx), dot(dy, dy)))); float al = t.a * (1. + lod * .22); al = clamp((al - .42) / max(fwidth(al), .02) + .5, 0., 1.); if (al < .06) discard;
  vec3 a = t.rgb * t.rgb * uLeaf * mix(.5, 1.75, vK.z) * mix(vec3(1.25, .95, .7), vec3(.85, 1., 1.05), fract(vK.z * 7.)); vec3 n = normalize(vN); float deep = mix(.14, 1., vK.y) * mix(.28, 1.25, vUv.y * vUv.y);
  vec3 light = skylight(vA * uLs, vB * uLs, vK.x * uLs) * deep; float d = dot(n, uSunDir); light += uSunCol * (max(0., d) * .6 + .10) * sunlit(vW, n * 3., .003) * deep; light += doorlight(vW, n) * .5;
  o = vec4(plate(air(a * light, vW)), al); }`
export const depthLeafFrag = /* glsl */`precision highp float; uniform sampler2D uSpray; in vec2 vUv; void main(){ if (texture(uSpray, vUv).a < .4) discard; }`

export const scrubVert = /* glsl */`
uniform float uTime, uSway; in vec3 aNor; in vec2 aUv; in vec4 aP; in vec2 aR; in vec4 aA, aB; in float aC; out vec2 vUv; out vec3 vW, vN; out vec4 vA, vB; out float vC, vH;
void main(){ float c = cos(aR.x), s = sin(aR.x); mat3 m = mat3(c, 0, -s, 0, 1, 0, s, 0, c); vec3 p = m * position * aP.w; vH = position.y; p.xz += sin(uTime * 1.1 + aP.x + p.y) * p.y * .03 * uSway; vW = p + aP.xyz - vec3(0, .06, 0); vN = m * aNor; vUv = aUv; vA = aA; vB = aB; vC = aC; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`
export const scrubFrag = LIGHT + /* glsl */`
uniform sampler2D uMap; uniform float uLs; uniform vec3 uLeaf; in vec2 vUv; in vec3 vW, vN; in vec4 vA, vB; in float vC, vH; out vec4 o;
void main(){ cut(vW); vec4 t = texture(uMap, vUv); float al = clamp((t.a - .4) / max(fwidth(t.a), .05) + .5, 0., 1.); if (al < .1) discard; vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; n = normalize(n + vec3(0, .6, 0));
  vec3 light = skylight(vA * uLs, vB * uLs, vC * uLs) * mix(.5, 1.1, smoothstep(0., .25, vH)); float d = dot(n, uSunDir); light += uSunCol * (max(0., d) + max(0., -d) * .35) * sunlit(vW + vec3(0, .15, 0), n, .003); light += doorlight(vW, n);
  o = vec4(plate(air(t.rgb * t.rgb * uLeaf * light, vW)), al); }`

export const skyVert = /* glsl */`out vec3 vD; uniform mat4 uInvPV; void main(){ vec4 a = uInvPV * vec4(position.xy, 1., 1.), b = uInvPV * vec4(position.xy, -1., 1.); vD = a.xyz / a.w - b.xyz / b.w; gl_Position = vec4(position.xy, 1., 1.); }`
export const skyFrag = LIGHT + /* glsl */`in vec3 vD; out vec4 o; void main(){ vec3 d = normalize(vD); float up = max(d.y * uFlip, d.y); if (uFlip < 0.) d.y = abs(d.y); vec3 q = d; q.y = max(q.y, .001); vec3 c = sky(q); c = mix(c, uFogCol, exp(-max(d.y, 0.) * 26.) * .55); o = vec4(plate(c), 1.); }`

// the sea: a still black mirror that answers to your feet
export const waterVert = /* glsl */`out vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }`
export const waterFrag = LIGHT + /* glsl */`
uniform sampler2D uMirror, uRipple, uShore; uniform mat4 uMirrorM; uniform vec4 uRippleAt, uShoreAt; uniform float uHasMirror, uCalm, uMirrorGrey; in vec3 vW; out vec4 o;
vec2 swell(vec2 p, float t){ vec2 g = vec2(0.); float a = 1., f = .23; for (int i = 0; i < 7; i++){ float an = float(i) * 2.399 + .6; vec2 d = vec2(cos(an), sin(an)); float ph = dot(p, d) * f + t * sqrt(f) * 1.35 + float(i) * 1.7; g += d * cos(ph + 1.7 * sin(dot(p, d.yx) * f * .61 + t * .2)) * a; a *= .78; f *= 1.72; } return g; }
void main(){ if (dot(uClip.xyz, vW) < uClip.w) discard; vec3 toEye = uCam - vW; float dist = length(toEye); vec3 v = toEye / dist; vec2 p = vW.xz;
  float fade = 1. / (1. + dist * .018); vec2 g = swell(p, uTime) * .0052 * uCalm; float patchy = fbm(vec3(p * .045 + uTime * .01, 2.)); g *= mix(.35, 1.7, smoothstep(.35, .7, patchy));
  vec2 r = (p - uRippleAt.xy) / uRippleAt.z + .5; vec2 rg = vec2(0.); if (all(greaterThan(r, vec2(.02))) && all(lessThan(r, vec2(.98)))) { float e = 1. / 512.; rg = vec2(texture(uRipple, r + vec2(e, 0)).r - texture(uRipple, r - vec2(e, 0)).r, texture(uRipple, r + vec2(0, e)).r - texture(uRipple, r - vec2(0, e)).r) * 5.; vec2 ed = smoothstep(vec2(.02), vec2(.12), r) * smoothstep(vec2(.98), vec2(.88), r); rg *= ed.x * ed.y; }
  float shore = texture(uShore, (p - uShoreAt.xy) / uShoreAt.zw).r * 6.; vec3 n = normalize(vec3(-(g + rg).x, 1., -(g + rg).y)); float ndv = max(dot(n, v), 0.); float F = .028 + .972 * pow(1. - ndv, 5.); F = mix(F, 1., .34);
  vec3 refl; vec3 rd = reflect(-v, n); rd.y = abs(rd.y) + .002;
  if (uHasMirror > .5) { vec4 m = uMirrorM * vec4(vW, 1.); vec2 u = m.xy / m.w; vec2 off = (g * vec2(.5, 3.6) * mix(.6, 1.25, vnoise(vec3(p * vec2(.5, 1.6), uTime * .12))) + rg * vec2(1.2, 1.8)) * mix(1., fade, .6); vec3 s = vec3(0.); float j = h12(gl_FragCoord.xy) - .5; for (int i = 0; i < 9; i++){ float k = (float(i) - 4. + j) / 4.; s += texture(uMirror, u + off + vec2(0., k * (.004 + .020 * (1. - fade)))).rgb; } refl = s / 9.; }
  else { refl = skyLod(rd, 2.); refl = plate(refl) * .75; }
  vec3 deep = irradiance(vec3(0, 1, 0)) * vec3(.012, .020, .024) + uSunCol * .004; deep = plate(deep);
  vec3 c = mix(deep, refl, F); float lap = vnoise(vec3(p * 1.7, uTime * .45)) ; float foam = smoothstep(.34 + .5 * lap, .05, shore) * smoothstep(.45, .75, vnoise(vec3(p * 13., uTime * .3))) * smoothstep(.4, .7, vnoise(vec3(p * 2.1, uTime * .2 + 5.))) + smoothstep(.012, .05, length(rg)) * .0; c += plate(irradiance(vec3(0, 1, 0)) * .10) * foam;
  vec3 h = normalize(uSunDir + v); vec2 gl = (swell(p * 5.3, uTime * 2.1) * .5 + swell(p.yx * 17., uTime * 3.7) * .5) * .036 + g * 3.; float gk = dot(normalize(vec3(-(gl + rg).x, 1., -(gl + rg).y)), h); c += plate(uSunCol) * (smoothstep(.9982, 1., gk) * .11 + pow(max(gk, 0.), 160.) * .05) * sunlit(vW, vec3(0, 1, 0), .002);
  float f = 1. - exp(-dist * uFogK); vec3 fc = plate(uFogCol); c = mix(c, fc, f); o = vec4(c, 1.); }`
export const rippleFrag = /* glsl */`precision highp float; uniform sampler2D uPrev; uniform vec2 uMove; uniform vec4 uDrop[6]; uniform float uN; in vec2 vUv; out vec4 o;
void main(){ vec2 u = vUv + uMove; float e = 1. / 512.; vec2 c = texture(uPrev, u).rg; if (any(lessThan(u, vec2(0.))) || any(greaterThan(u, vec2(1.)))) c = vec2(0.);
  float s = (texture(uPrev, u + vec2(e, 0)).r + texture(uPrev, u - vec2(e, 0)).r + texture(uPrev, u + vec2(0, e)).r + texture(uPrev, u - vec2(0, e)).r) * .25; float vel = c.g + (s - c.r) * 1.35; vel *= .9935; float h = (c.r + vel) * .9985;
  for (int i = 0; i < 6; i++) { float d = length(vUv - uDrop[i].xy) * 512. / uDrop[i].z; h += uDrop[i].w * (1. - d * d * .5) * exp(-d * d * .5); } vec2 b = smoothstep(vec2(0.), vec2(.04), vUv) * smoothstep(vec2(1.), vec2(.96), vUv); o = vec4(vec2(h, vel) * b.x * b.y, 0., 1.); }`

export const doorVert = /* glsl */`out vec4 vC; out vec2 vQ; void main(){ vQ = uv; vC = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position = vC; }`
export const doorFrag = /* glsl */`precision highp float; uniform sampler2D uView; uniform vec3 uFlat; uniform float uLive; in vec4 vC; in vec2 vQ; out vec4 o; void main(){ vec2 u = vC.xy / vC.w * .5 + .5; vec3 c = uLive > .5 ? texture(uView, u).rgb : uFlat; vec2 e = min(vQ, 1. - vQ); float deep = smoothstep(.0, .42, e.x) * smoothstep(.0, .5, 1. - vQ.y) ; c *= mix(1., mix(.1, .62, deep), smoothstep(5., 26., vC.w)); o = vec4(c, 1.); }`

export const quadVert = /* glsl */`out vec2 vUv; void main(){ vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`
export const bloomFrag = /* glsl */`precision highp float; uniform sampler2D uT; uniform vec2 uStep; in vec2 vUv; out vec4 o; void main(){ vec3 s = vec3(0.); float w = 0.; for (int i = -6; i <= 6; i++){ float k = exp(-float(i * i) / 14.); s += min(texture(uT, vUv + uStep * float(i)).rgb, vec3(4.)) * k; w += k; } o = vec4(s / w, 1.); }`
export const eyeFrag = /* glsl */`precision highp float; uniform sampler2D uT, uWas; uniform float uK; out vec4 o; void main(){ float s = 0., w = 0.; for (int i = 0; i < 12; i++) for (int j = 0; j < 16; j++) { vec2 u = (vec2(i, j) + .5) / vec2(12., 16.); float k = exp(-dot(u - .5, u - .5) * 3.); s += log(.004 + dot(texture(uT, u).rgb, vec3(.33))) * k; w += k; } o = vec4(mix(texture(uWas, vec2(.5)).r, s / w, uK), 0., 0., 1.); }`
export const finalFrag = /* glsl */`precision highp float; uniform sampler2D uEye; uniform float uOpen; uniform sampler2D uT, uB, uPaint; uniform float uTime, uGrain, uPaintMix, uFade, uDip; uniform vec2 uRes; uniform vec4 uLens, uPaintLens; in vec2 vUv; out vec4 o;
float h(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main(){ vec3 c = texture(uT, vUv).rgb; vec3 b = texture(uB, vUv).rgb; c = mix(c, b, .10) + max(b - .55, 0.) * .22;
  float ev = clamp(pow(.125 / exp(texture(uEye, vec2(.5)).r), .62), .86, 5.5); c *= mix(1., ev, uOpen);                 // eyes that get used to the dark
  float lum = dot(c, vec3(.3, .55, .15));
  float shade = exp(-lum * 16.);        // 1 in deep shade, 0 in the light
  c *= 1. + mix(.0, 2.8, smoothstep(1.3, 2.4, ev)) * shade * uOpen;   // open the shade when most of the view is dark, leave the light alone
  c = c / (1. + max(c - .62, 0.) * .72);                                         // a soft shoulder, so skies keep the painter's colours
  c = pow(max(c, 0.), vec3(1. / 2.2)); c = mix(c, c * c * (3. - 2. * c), .55); c = mix(vec3(dot(c, vec3(.3, .55, .15))), c, 1.0);
  if (uPaintMix > 0.) { // the scan, seen through the same lens as the 3D camera, dissolving stroke by stroke
    vec2 r = (vUv * 2. - 1. - uLens.zw) / uLens.xy; vec2 u = vec2(r.x * uPaintLens.x + uPaintLens.z, r.y * uPaintLens.x * uPaintLens.w + uPaintLens.y); vec3 p = texture(uPaint, u).rgb; float in_ = step(0., u.x) * step(u.x, 1.) * step(0., u.y) * step(u.y, 1.);
    float stroke = n2(u * vec2(46., 150.) + n2(u * 9.) * 6.) * .5 + n2(u * vec2(190., 420.)) * .2 + dot(p, vec3(.3)) * .3; float k = smoothstep(-.12, .12, uPaintMix * 1.9 - .45 - stroke - (u.y < .25 ? -.22 + .0 : (u.y - .25) * -.18)); k = uPaintMix >= 1. ? 1. : k; c = mix(c, p, k * in_); }
  // grain changes twelve times a second, like film
  float g = (h(vUv * uRes + floor(uTime * 12.) * 7.31) - .5); float l = dot(c, vec3(.33)); 
  c += g * uGrain * (.35 + .9 * l * (2. - 1.6 * l));                              // most of it in the mid greys, as on paper
  vec2 v = vUv - .5; c *= 1. - dot(v, v) * .42 * (1. - uPaintMix); c = mix(c, vec3(.012, .014, .018), uDip); o = vec4(c * uFade, 1.); }`

export const figVert = /* glsl */`
#include <common>
#include <skinning_pars_vertex>
out vec3 vW, vN, vWear; out vec2 vUv;
#ifndef USE_UV
in vec2 aUvX;
#endif
void main(){ vec3 objectNormal = normal; vec3 transformed = position; vUv = uv; vWear = vec3(1.);
#if defined(USE_COLOR) || defined(USE_COLOR_ALPHA)
  vWear = color.rgb;
#endif

#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <skinning_vertex>
  vec4 w = modelMatrix * vec4(transformed, 1.); vW = w.xyz; vN = mat3(modelMatrix) * objectNormal; gl_Position = projectionMatrix * viewMatrix * w; }`.replace(/#ifndef USE_UV[\s\S]*?#endif\n/, '')
export const figFrag = LIGHT + /* glsl */`
uniform sampler2D uMap, uNorm, uOcc; uniform vec3 uTone; uniform float uCloth, uBump, uGhost, uFoot; in vec3 vW, vN, vWear; in vec2 vUv; out vec4 o;
void main(){ if (uGhost > .5 && vW.y - uFoot < .02 + .55 * h12(gl_FragCoord.xy)) discard;  cut(vW); vec3 t = texture(uMap, vUv).rgb; vec3 a = t * uTone * vWear; float occ = texture(uOcc, vUv).r; float hid = occ * occ; a *= mix(1., smoothstep(.0, .42, dot(t, vec3(.33))), uCloth); vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
  if (uBump > 0.) { vec3 dp = dFdx(vW), dq = dFdy(vW); vec2 du = dFdx(vUv), dv = dFdy(vUv); vec3 T = dp * dv.y - dq * du.y, B = dq * du.x - dp * dv.x; float k = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); vec2 m = (texture(uNorm, vUv).rg * 2. - 1.) * uBump; n = normalize(n + (T * m.x - B * m.y) * k * sign(du.x * dv.y - du.y * dv.x)); }
  vec3 light = irradiance(n) * (.62 + .2 * n.y) * mix(1., .72, uCloth); float d = dot(n, uSunDir); light += uSunCol * (max(0., d) * mix(1., .40, uCloth) + uCloth * max(0., .35 + d * .4) * .14) * sunlit(vW, n, .002) + doorlight(vW, n); vec3 v = normalize(uCam - vW);
  light += uCloth * irradiance(vec3(0, 1, 0)) * pow(1. - max(dot(n, v), 0.), 3.) * .35; light *= mix(.06, 1., hid); o = vec4(plate(air(a * light, vW)), 1.); }`
