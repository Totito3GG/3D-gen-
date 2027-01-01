/* Le decodeur du VAE et l'affichage des nuages de points, sans bibliotheque.
   Les poids viennent de demo/vae.js, cree par : python -m src.formes_web */
(function () {
  "use strict";
  const VIRIDIS = [[68,1,84],[72,40,120],[62,74,137],[49,104,142],[38,130,142],[31,158,137],[53,183,121],[109,205,89],[180,222,44]];
  const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const PALETTE = Array.from({ length: 64 }, (_, n) => {
    const x = Math.min(.999, n / 63) * (VIRIDIS.length - 1), i = Math.floor(x), f = x - i;
    return "rgb(" + VIRIDIS[i].map((v, k) => Math.round(v + (VIRIDIS[i + 1][k] - v) * f)).join(",") + ")";
  });
  const octets = b64 => { const s = atob(b64), o = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) o[i] = s.charCodeAt(i); return o.buffer; };

  /* Meme calcul que VAE.decoder dans le notebook 03 : trois couches denses, ReLU entre elles. */
  window.creerDecodeur = function (M) {
    const emb = new Float32Array(octets(M.classe));
    const couches = M.couches.map(c => {
      const q = new Int16Array(octets(c.w)), w = new Float32Array(q.length);
      for (let i = 0; i < q.length; i++) w[i] = q[i] * c.echelle;
      return { e: c.e, s: c.s, w, b: new Float32Array(octets(c.b)) };
    });
    return function (z, classe) {
      let x = new Float32Array(M.latent + 16);
      x.set(z); x.set(emb.subarray(classe * 16, classe * 16 + 16), M.latent);
      couches.forEach((c, n) => {
        const y = new Float32Array(c.s), dernier = n === couches.length - 1;
        for (let i = 0; i < c.s; i++) {
          let v = c.b[i];
          for (let j = 0, d = i * c.e; j < c.e; j++) v += c.w[d + j] * x[j];
          y[i] = dernier || v > 0 ? v : 0;
        }
        x = y;
      });
      return x;
    };
  };

  function normale() { return Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random()); }

  function demarrer(racine, M) {
    const $ = s => racine.querySelector(s), decoder = creerDecodeur(M), N = M.n;
    const toile = $("canvas"), ctx = toile.getContext("2d"), glisse = $("input[type=range]"), texte = $("[data-etat]");
    let classe = 0, z = null, zAvant = null, compte = 0;
    let lacet = -.7, tangage = .3, touche = false, sale = true, actuel = new Float32Array(N * 3), depart = null, cible = null, t0 = 0;

    function montrer(nuage, anime) {
      if (anime && !calme) { depart = actuel.slice(); cible = nuage; t0 = performance.now(); } else { actuel = nuage.slice(); cible = null; }
      sale = true;
    }
    function generer(nouvelleClasse) {
      zAvant = nouvelleClasse ? null : z;
      z = Float32Array.from({ length: M.latent }, normale);
      const t = performance.now(), nuage = decoder(z, classe), ms = Math.max(1, Math.round(performance.now() - t));
      compte++;
      montrer(nuage, true);
      glisse.value = 100; glisse.disabled = !zAvant;
      texte.textContent = M.classes[classe] + (classe === 2 ? " généré en " : " générée en ") + ms + " ms sur cet ordinateur.";
    }
    racine.querySelectorAll("[data-classe]").forEach(b => b.addEventListener("click", () => {
      classe = +b.dataset.classe;
      racine.querySelectorAll("[data-classe]").forEach(x => x.setAttribute("aria-pressed", x === b));
      generer(true);
    }));
    $("[data-generer]").addEventListener("click", () => generer(false));
    /* Interpolation du cours : z = alpha * z1 + (1 - alpha) * z2, puis decodage. */
    glisse.addEventListener("input", () => {
      const a = glisse.value / 100;
      montrer(decoder(z.map((v, i) => a * v + (1 - a) * zAvant[i]), classe), false);
      texte.textContent = a === 1 ? "Forme actuelle." : a === 0 ? "Forme précédente." : "Mélange : " + glisse.value + " % de la forme actuelle.";
    });

    let x0 = 0, y0 = 0, tenu = false;
    const borne = v => Math.max(-1.4, Math.min(1.4, v));
    toile.addEventListener("pointerdown", e => { tenu = touche = true; x0 = e.clientX; y0 = e.clientY; toile.setPointerCapture(e.pointerId); });
    toile.addEventListener("pointermove", e => {
      if (!tenu) return;
      lacet += (e.clientX - x0) * .009; tangage = borne(tangage + (e.clientY - y0) * .009); x0 = e.clientX; y0 = e.clientY; sale = true;
    });
    ["pointerup", "pointercancel"].forEach(n => toile.addEventListener(n, () => { tenu = false; }));
    toile.addEventListener("keydown", e => {
      const p = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1] }[e.key];
      if (p) { e.preventDefault(); touche = sale = true; lacet += p[0]; tangage = borne(tangage + p[1]); }
    });
    new ResizeObserver(() => { sale = true; }).observe(toile);

    const ordre = Array.from({ length: N }, (_, i) => i), P = new Float32Array(N * 4);
    function dessiner() {
      const dpr = Math.min(2, devicePixelRatio || 1), L = toile.clientWidth, H = toile.clientHeight;
      if (toile.width !== Math.round(L * dpr) || toile.height !== Math.round(H * dpr)) { toile.width = Math.round(L * dpr); toile.height = Math.round(H * dpr); }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, L, H);
      const cl = Math.cos(lacet), sl = Math.sin(lacet), ct = Math.cos(tangage), st = Math.sin(tangage), s = Math.min(L, H) * 1.5;
      let bas = 9, haut = -9;
      for (let i = 0; i < N; i++) { const h = actuel[3 * i + 2]; if (h < bas) bas = h; if (h > haut) haut = h; }
      for (let i = 0; i < N; i++) {
        const x = actuel[3 * i], y = actuel[3 * i + 1], h = actuel[3 * i + 2], u = x * cl - y * sl, v = x * sl + y * cl;
        const prof = v * ct - h * st, e = s / (3.1 + prof);
        P[4 * i] = L / 2 + u * e; P[4 * i + 1] = H / 2 - (h * ct + v * st) * e; P[4 * i + 2] = prof; P[4 * i + 3] = (h - bas) / (haut - bas || 1);
      }
      ordre.sort((a, b) => P[4 * b + 2] - P[4 * a + 2]);
      const r = Math.max(2, Math.min(L, H) / 150);
      for (const i of ordre) {
        ctx.fillStyle = PALETTE[Math.floor(P[4 * i + 3] * 63)];
        ctx.globalAlpha = Math.max(.4, Math.min(1, .9 - P[4 * i + 2] * .5));
        ctx.beginPath(); ctx.arc(P[4 * i], P[4 * i + 1], r * 3.1 / (3.1 + P[4 * i + 2]), 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    let avant = 0;
    requestAnimationFrame(function boucle(t) {
      if (cible) {
        const f = Math.min(1, (t - t0) / 600), g = 1 - Math.pow(1 - Math.max(0, f), 3);
        for (let j = 0; j < actuel.length; j++) actuel[j] = depart[j] + (cible[j] - depart[j]) * g;
        if (f === 1) cible = null;
        sale = true;
      }
      if (!touche && !calme) { lacet += Math.min(50, t - avant) * .00028; sale = true; }   /* tourne jusqu'au premier geste */
      avant = t;
      if (sale && toile.clientWidth) { sale = false; dessiner(); }
      requestAnimationFrame(boucle);
    });
    generer(true);
  }

  /* Sans vae.js, la page garde l'image des meubles deja generes. */
  window.chargerModele = function (racine, fichier, pret) {
    const s = document.createElement("script"), texte = racine.querySelector("[data-etat]");
    texte.textContent = "Chargement du modèle…";
    s.onerror = () => { texte.textContent = "Voici douze formes tirées au hasard par le modèle."; };
    s.onload = () => { racine.classList.add("pret"); demarrer(racine, window.VAE); if (pret) pret(); };
    s.src = fichier;
    document.body.appendChild(s);
  };
})();
