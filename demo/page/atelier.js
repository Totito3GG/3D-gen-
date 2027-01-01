/* Envoi de photos, suivi de la creation et galerie. Parle a app.py ; sans lui, la page reste une vitrine. */
(function () {
  "use strict";
  const $ = id => document.getElementById(id), PHOTO = /\.(jpe?g|png)$/i, VIDEO = /\.(mp4|mov|m4v|mkv|webm|avi)$/i;
  const nombre = (v, d) => Number(v).toLocaleString("fr-FR", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
  let fichiers = [], suivi = null, minuterie = 0;

  async function api(chemin, options) {
    const r = await fetch("/api/" + chemin, options), d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.erreur || "L'application ne répond pas correctement.");
    return d;
  }
  function montrer(nom) {
    const sans = nom === "hors-ligne";   /* sans l'application, le formulaire reste visible mais inactif */
    $("hors-ligne").hidden = !sans; $("envoi").hidden = nom === "suivi"; $("suivi").hidden = nom !== "suivi";
    $("envoi").classList.toggle("inactif", sans);
    $("envoi").querySelectorAll("input,button").forEach(x => { x.disabled = sans; });
  }
  /* Page ouverte comme un fichier : surveille le lancement de l'application. */
  async function detecter() {
    try { await fetch("http://localhost:8006/api/etat", { mode: "no-cors" }); $("detection").textContent = "L'application est lancée, vous pouvez l'ouvrir."; }
    catch (x) { $("detection").textContent = "L'application n'est pas encore lancée."; setTimeout(detecter, 3000); }
  }
  function bouton(texte, style, action) { const b = document.createElement("button"); b.type = "button"; b.className = "bouton " + style; b.textContent = texte; if (action) b.addEventListener("click", action); return b; }

  /* ---- choix des fichiers ---- */
  function choisir(liste) {
    const tous = [...liste], heic = tous.filter(f => /\.(heic|heif)$/i.test(f.name)).length;
    fichiers = tous.filter(f => PHOTO.test(f.name) || VIDEO.test(f.name)).sort((a, b) => a.name.localeCompare(b.name, "fr", { numeric: true }));
    const p = fichiers.filter(f => PHOTO.test(f.name)).length, v = fichiers.length - p;
    const mots = [p && p + (p > 1 ? " photos" : " photo"), v && v + (v > 1 ? " vidéos" : " vidéo")].filter(Boolean).join(" et ");
    $("choisis").textContent = mots ? mots + ", " + nombre(fichiers.reduce((s, f) => s + f.size, 0) / 1e6) + " Mo" : "ou cliquez pour les choisir";
    $("depot").classList.toggle("rempli", !!fichiers.length);
    $("erreur-envoi").textContent = heic ? heic + " photos HEIC ignorées. Exportez-les en JPG, ou réglez l'iPhone sur « Le plus compatible »."
      : !v && p && p < 20 ? "Il faut au moins 20 photos, et 50 ou plus pour un bon résultat." : "";
  }
  $("fichiers").addEventListener("change", e => choisir(e.target.files));
  ["dragenter", "dragover"].forEach(n => $("depot").addEventListener(n, e => { e.preventDefault(); $("depot").classList.add("survol"); }));
  ["dragleave", "drop"].forEach(n => $("depot").addEventListener(n, e => { e.preventDefault(); $("depot").classList.remove("survol"); }));
  $("depot").addEventListener("drop", e => { if (!$("fichiers").disabled) choisir(e.dataTransfer.files); });

  $("envoi").addEventListener("submit", async e => {
    e.preventDefault();
    const f = e.target, photos = fichiers.filter(x => PHOTO.test(x.name)).length, valider = f.querySelector("[type=submit]");
    if (!fichiers.length) { $("erreur-envoi").textContent = "Choisissez d'abord des photos ou une vidéo."; return; }
    if (photos === fichiers.length && photos < 20) { $("erreur-envoi").textContent = "Il faut au moins 20 photos, et 50 ou plus pour un bon résultat."; return; }
    valider.disabled = true; $("erreur-envoi").textContent = "";
    try {
      const { id } = await api("objets", { method: "POST", body: JSON.stringify({ nom: f.nom.value, qualite: f.qualite.value }) });
      for (let i = 0; i < fichiers.length; i++) {
        valider.textContent = "Envoi " + (i + 1) + " sur " + fichiers.length;
        await api("objets/" + id + "/fichiers/" + i + fichiers[i].name.match(/\.[^.]+$/)[0].toLowerCase(), { method: "PUT", body: fichiers[i] });
      }
      await api("objets/" + id + "/lancer", { method: "POST" });
      suivre(id);
    } catch (x) { $("erreur-envoi").textContent = x.message; }
    valider.disabled = false; valider.textContent = "Créer l'objet 3D";
  });

  /* ---- suivi ---- */
  function suivre(id) { suivi = id; montrer("suivi"); actualiser(); }
  function recommencer() { suivi = null; fichiers = []; $("envoi").reset(); choisir([]); montrer("envoi"); }
  function afficherSuivi(o) {
    $("suivi-nom").textContent = o.etat === "fini" ? o.nom + " est prêt" : o.etat === "cours" ? "Création : " + o.nom : o.nom;
    document.querySelectorAll(".avance li").forEach((li, i) => {
      li.className = i < o.etape ? "fait" : i === o.etape && o.etat === "cours" ? "actif" : "";
      if (li.className === "actif") li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    });
    const b = $("barre"), cours = o.etat === "cours";
    b.hidden = !cours;
    if (o.etape === 2 && o.progression) b.value = o.progression; else b.removeAttribute("value");
    const min = Math.floor((Date.now() / 1000 - (o.debut || 0)) / 60);
    $("suivi-detail").textContent = cours ? (o.detail || "") + (min >= 1 ? " Depuis " + min + " min." : "") : o.etat === "annule" ? "Création annulée." : o.etat === "fini" ? "Créé en " + duree(o.mesures.duree_s) + "." : "";
    $("erreur-suivi").textContent = o.etat === "erreur" ? o.erreur : "";
    const actions = [];
    if (cours) actions.push(bouton("Annuler", "bord", () => api("objets/" + o.id + "/annuler", { method: "POST" }).then(actualiser)));
    else {
      if (o.etat === "fini") { const x = bouton("Explorer en 3D", "rose"); x.dataset.scene = "../objets/" + o.id + "/scene.html"; x.dataset.nom = o.nom; actions.push(x); }
      else actions.push(bouton("Réessayer", "rose", () => api("objets/" + o.id + "/lancer", { method: "POST" }).then(actualiser, e => { $("erreur-suivi").textContent = e.message; })));
      actions.push(bouton("Créer un autre objet", "bord", recommencer));
    }
    const cle = o.id + o.etat;
    if ($("suivi-actions").dataset.cle !== cle) { $("suivi-actions").dataset.cle = cle; $("suivi-actions").replaceChildren(...actions); }
  }
  const duree = s => s < 90 ? Math.round(s) + " s" : Math.round(s / 60) + " min";

  /* ---- galerie ---- */
  function carte(o) {
    const a = document.createElement("article"), v = bouton("", "", null), i = document.createElement("img"), s = document.createElement("span"), h = document.createElement("h3"), dl = document.createElement("dl"), m = o.mesures;
    a.className = "objet"; a.dataset.id = o.id; v.className = "vignette"; v.dataset.scene = "../objets/" + o.id + "/scene.html"; v.dataset.nom = o.nom;
    i.src = "../objets/" + o.id + "/vignette.jpg"; i.alt = ""; s.textContent = "Explorer en 3D"; v.append(i, s); h.textContent = o.nom;
    [["Images", m.images_placees + " sur " + m.images], ["PSNR", m.psnr ? nombre(m.psnr, 1) + " dB" : "non mesuré"], ["SSIM", m.ssim ? nombre(m.ssim, 3) : "non mesuré"],
     ["Gaussiennes", nombre(m.nb_gaussiennes)], ["Taille", nombre(m.taille_mo, 1) + " Mo"], ["Durée", duree(m.duree_s)]].forEach(([t, d]) => {
      const x = document.createElement("div"), dt = document.createElement("dt"), dd = document.createElement("dd"); dt.textContent = t; dd.textContent = d; x.append(dt, dd); dl.append(x);
    });
    a.append(v, h, dl); return a;
  }
  async function actualiser() {
    clearTimeout(minuterie);
    try {
      const l = await api("objets"), deja = new Set([...document.querySelectorAll(".objet[data-id]")].map(x => x.dataset.id));
      l.filter(o => o.etat === "fini" && !deja.has(o.id)).reverse().forEach(o => $("objets").prepend(carte(o)));
      const o = l.find(x => x.id === suivi);
      if (o) { afficherSuivi(o); if (o.etat === "cours") minuterie = setTimeout(actualiser, 1500); }
    } catch (x) {
      if (suivi) { $("erreur-suivi").textContent = "L'application ne répond plus. Vérifiez que la fenêtre de Lancer.bat est ouverte."; minuterie = setTimeout(actualiser, 4000); }
    }
  }

  (async function () {
    if (!/^http:\/\/(localhost|127\.0\.0\.1)/.test(location.href)) { montrer("hors-ligne"); if (location.protocol === "file:") detecter(); return; }
    try {
      const e = await api("etat");
      montrer("envoi");
      if (e.manque.length) { $("erreur-envoi").textContent = "Pas encore prêt. Il manque : " + e.manque.join(", ") + "."; $("envoi").querySelector("[type=submit]").disabled = true; }
      if (e.cours) suivre(e.cours); else actualiser();
    } catch (x) { montrer("hors-ligne"); }
  })();
})();
