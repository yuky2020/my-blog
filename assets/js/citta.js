// La città in home: l'immagine è resa in caratteri da terminale e si decifra verso destra e sotto il puntatore.
// Senza WebGL resta l'immagine di sfondo messa dal CSS.
(() => {
  const tela = document.querySelector("#citta");
  if (!tela) return;
  const gl = tela.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return;
  const fermo = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SEGNI = " .:-=+*01<>/x7#%A8&@";
  const V = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";
  const F = `precision highp float;
uniform sampler2D img,zeta,font;uniform vec2 ris,cella,mira,fuoco;uniform float t,n,avvio,stretto;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec2 uv(vec2 px){ // come object-fit:cover, centrato sul punto di fuoco
  float a=ris.x/ris.y,b=16./9.;vec2 s=a>b?vec2(1.,b/a):vec2(a/b,1.);
  vec2 o=clamp(fuoco-s*.5,vec2(0.),1.-s);return o+px/ris*s;}
vec3 foto(vec2 u){float z=texture2D(zeta,u).r;vec2 m=(mira/ris-.5)*vec2(1.,.5);
  return texture2D(img,clamp(u*.975+.0125+m*(z-.35)*.022,0.,1.)).rgb;}
void main(){
  vec2 px=vec2(gl_FragCoord.x,ris.y-gl_FragCoord.y);
  vec2 c=floor(px/cella),f=fract(px/cella),centro=(c+.5)*cella;
  vec3 k=foto(uv(centro)),nitido=foto(uv(px));
  float l=dot(k,vec3(.35,.45,.3)),r=h(c),r2=h(c+floor(t*(1.5+4.*r))*.37);
  // colonne di codice che scendono
  float col=h(vec2(c.x,3.)),testa=fract(t*(.05+.09*col)+col*7.-c.y*cella.y/ris.y*.55);
  float scia=step(.72,col)*smoothstep(.72,1.,testa);
  float i=clamp(pow(l,.72)*1.25+(r2-.5)*.12+scia*.35,0.,.999);
  float g=floor(i*n);if(r>.93)g=floor(r2*n);
  float a=texture2D(font,vec2((g+f.x)/n,f.y)).r;
  vec3 tinta=mix(k*1.75+.05,vec3(.45,.92,1.),scia*.55);
  vec3 testo=vec3(.035,.038,.062)+k*.16+tinta*a*(.55+l*.9);
  // quanto è decifrato: da sinistra a destra (o dall'alto in basso sul telefono), più una lente sul puntatore
  float x=mix(px.x/ris.x,px.y/ris.y,stretto);
  float d=smoothstep(.44,.62,x+(r-.5)*.22+(h(c.yy+9.)-.5)*.05);
  d=max(d,1.-smoothstep(.55,1.,distance(px,mira)/(ris.y*.17)+(r-.5)*.5));
  d*=smoothstep(0.,1.,avvio*1.6-r*.6);
  vec3 o=mix(testo,nitido,step(.5,d));
  o+=step(.5,d)*tinta*a*.05*step(d,.999);
  // pioggia
  for(int j=0;j<3;j++){float s=float(j);vec2 q=px/ris.y;q.x+=q.y*.09;q*=vec2(70.+s*45.,2.2+s);
    float w=h(vec2(floor(q.x),s));q.y-=t*(2.6+w*2.+s);float e=h(vec2(floor(q.x),floor(q.y)+s*9.));
    o+=step(.9,e)*smoothstep(.0,.9,fract(q.y))*smoothstep(.5,.1,abs(fract(q.x)-.5))*vec3(.10,.15,.20)*step(.5,d);}
  o*=1.-.10*step(.5,fract(px.y/(cella.y*.25)));
  gl_FragColor=vec4(o,1.);}`;
  const ombra = (tipo, src) => { const s = gl.createShader(tipo); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw gl.getShaderInfoLog(s); gl.attachShader(P, s); };
  const P = gl.createProgram();
  try { ombra(gl.VERTEX_SHADER, V); ombra(gl.FRAGMENT_SHADER, F); } catch (e) { console.warn("citta:", e); return; }
  gl.linkProgram(P); if (!gl.getProgramParameter(P, gl.LINK_STATUS)) return;
  gl.useProgram(P);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const p = gl.getAttribLocation(P, "p"); gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
  const u = (n) => gl.getUniformLocation(P, n), U = Object.fromEntries(["ris", "cella", "mira", "fuoco", "t", "n", "avvio", "stretto"].map((n) => [n, u(n)]));
  const trama = (i, nome, src) => {
    gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src);
    for (const [a, b] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
    gl.uniform1i(u(nome), i);
  };
  const carica = (src) => new Promise((si, no) => { const i = new Image(); i.onload = () => si(i); i.onerror = no; i.src = src; });

  let W = 0, H = 0, dpr = 1, mira = [-9999, -9999], meta = [-9999, -9999], inizio = 0, visibile = true, ultimo = 0, giro = 0;
  const caratteri = () => {
    const a = Math.round(8 * dpr), b = Math.round(14 * dpr), c = document.createElement("canvas"), x = c.getContext("2d");
    c.width = a * SEGNI.length; c.height = b; x.fillStyle = "#000"; x.fillRect(0, 0, c.width, b);
    x.fillStyle = "#fff"; x.font = `800 ${Math.round(12.5 * dpr)}px "JetBrains Mono",monospace`; x.textAlign = "center"; x.textBaseline = "middle";
    [...SEGNI].forEach((s, i) => x.fillText(s, (i + .5) * a, b / 2));
    trama(2, "font", c); gl.uniform2f(U.cella, a, b); gl.uniform1f(U.n, SEGNI.length);
  };
  const misura = () => {
    dpr = Math.min(devicePixelRatio || 1, 1.75);
    W = tela.width = Math.round(tela.clientWidth * dpr); H = tela.height = Math.round(tela.clientHeight * dpr);
    const stretto = tela.clientWidth < 760;
    gl.viewport(0, 0, W, H); gl.uniform2f(U.ris, W, H); gl.uniform1f(U.stretto, stretto ? 1 : 0);
    gl.uniform2f(U.fuoco, stretto ? .69 : .5, .5); caratteri(); if (inizio) disegna(performance.now());
  };
  const disegna = (ora) => {
    const s = (ora - inizio) / 1000;
    mira = mira.map((v, i) => v < -999 || meta[i] < -999 ? meta[i] : v + (meta[i] - v) * .14);
    gl.uniform2f(U.mira, ...(mira[0] < -999 ? [W * .5, -H] : mira)); gl.uniform1f(U.t, fermo ? 3 : s + 3); gl.uniform1f(U.avvio, fermo ? 1 : Math.min(1, s / 1.3));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const ciclo = (ora) => {
    giro = 0; if (!visibile || document.hidden) return;
    if (ora - ultimo > 30) { ultimo = ora; disegna(ora); }
    giro = requestAnimationFrame(ciclo);
  };
  const avanti = () => { if (!fermo && !giro && inizio) giro = requestAnimationFrame(ciclo); };
  Promise.all([carica(tela.dataset.img), carica(tela.dataset.zeta), document.fonts.load('800 12px "JetBrains Mono"')]).then(([a, b]) => {
    trama(0, "img", a); trama(1, "zeta", b); inizio = performance.now(); misura(); tela.classList.add("viva");
    new ResizeObserver(misura).observe(tela);
    new IntersectionObserver(([e]) => { visibile = e.isIntersecting; avanti(); }).observe(tela);
    document.addEventListener("visibilitychange", avanti);
    if (matchMedia("(hover: hover)").matches && !fermo) {
      const eroe = tela.parentElement;
      eroe.addEventListener("pointermove", (e) => { const r = tela.getBoundingClientRect(); meta = [(e.clientX - r.left) * dpr, (e.clientY - r.top) * dpr]; });
      eroe.addEventListener("pointerleave", () => (meta = [-9999, -9999]));
    }
    avanti();
  }).catch(() => {});
})();
