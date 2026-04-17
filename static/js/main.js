function ajouterClasseJs() {
  if (typeof document === "undefined" || !document.documentElement) {
    return;
  }
  document.documentElement.classList.add("js");
}

const CHAMPS_VIOLATION = [
  "id",
  "etablissement_id",
  "id_poursuite",
  "business_id",
  "etablissement_nom",
  "proprietaire",
  "adresse",
  "ville",
  "date",
  "date_jugement",
  "statut",
  "date_statut",
  "categorie",
  "montant",
  "description"
];

function obtenirElementsRechercheDates() {
  return {
    form: document.getElementById("date-search-form"),
    dateDebut: document.getElementById("du"),
    dateFin: document.getElementById("au"),
    authUsername: document.getElementById("d3-auth-username"),
    authPassword: document.getElementById("d3-auth-password"),
    feedback: document.getElementById("date-search-feedback"),
    resultats: document.getElementById("date-search-results"),
    resume: document.getElementById("date-search-summary"),
    corps: document.getElementById("date-search-body")
  };
}

function obtenirElementsRechercheEtablissement() {
  return {
    form: document.getElementById("restaurant-search-form"),
    select: document.getElementById("restaurant-search-select"),
    feedback: document.getElementById("restaurant-search-feedback"),
    resultats: document.getElementById("restaurant-search-results"),
    resume: document.getElementById("restaurant-search-summary"),
    corps: document.getElementById("restaurant-search-body")
  };
}

function obtenirElementsPlainte() {
  return {
    form: document.getElementById("complaint-form"),
    feedback: document.getElementById("complaint-feedback"),
    nomEtablissement: document.getElementById(
      "complaint-nom-etablissement"
    ),
    adresse: document.getElementById("complaint-adresse"),
    ville: document.getElementById("complaint-ville"),
    dateVisite: document.getElementById("complaint-date-visite"),
    nomClient: document.getElementById("complaint-nom-client"),
    prenomClient: document.getElementById("complaint-prenom-client"),
    description: document.getElementById("complaint-description")
  };
}

function obtenirElementsInscription() {
  return {
    form: document.getElementById("registration-form"),
    feedback: document.getElementById("registration-feedback"),
    nomComplet: document.getElementById("registration-name"),
    courriel: document.getElementById("registration-email"),
    motDePasse: document.getElementById("registration-password"),
    etablissements: document.getElementById("registration-watchlist-select")
  };
}

function obtenirElementsConnexion() {
  return {
    form: document.getElementById("login-form"),
    feedback: document.getElementById("login-feedback"),
    courriel: document.getElementById("login-email"),
    motDePasse: document.getElementById("login-password")
  };
}

function obtenirElementsProfil() {
  return {
    form: document.getElementById("watchlist-form"),
    feedback: document.getElementById("watchlist-feedback"),
    input: document.getElementById("watchlist-input"),
    datalist: document.getElementById("watchlist-options"),
    liste: document.getElementById("watchlist-list"),
    vide: document.getElementById("watchlist-empty"),
    photoForm: document.getElementById("profile-photo-form"),
    photoInput: document.getElementById("profile-photo-input"),
    photoFeedback: document.getElementById("profile-photo-feedback")
  };
}

function obtenirElementsDesabonnement() {
  return {
    panel: document.getElementById("unsubscribe-panel"),
    form: document.getElementById("unsubscribe-form"),
    feedback: document.getElementById("unsubscribe-feedback"),
    bouton: document.getElementById("unsubscribe-confirm")
  };
}

function viderElement(element) {
  element.replaceChildren();
}

function masquerResultats(elements) {
  viderElement(elements.corps);
  elements.resultats.hidden = true;
  elements.resultats.classList.add("d-none");
  elements.resume.textContent = "";
}

function afficherMessage(elements, message, tone) {
  const boite = document.createElement("div");
  boite.className = "alert alert-" + tone + " mb-0";
  boite.role = "alert";
  boite.textContent = message;
  viderElement(elements.feedback);
  elements.feedback.appendChild(boite);
}

function effacerMessage(elements) {
  viderElement(elements.feedback);
}

function validerDates(dateDebut, dateFin) {
  if (!dateDebut || !dateFin) {
    return "Les deux dates sont obligatoires.";
  }
  if (dateDebut > dateFin) {
    return "La date du doit etre anterieure ou egale a la date au.";
  }
  return "";
}

function memoriserIntervalleRecherche(elements, dateDebut, dateFin) {
  elements.form.dataset.dateDebut = dateDebut;
  elements.form.dataset.dateFin = dateFin;
}

function lireIntervalleRecherche(elements) {
  return {
    dateDebut: elements.form.dataset.dateDebut || "",
    dateFin: elements.form.dataset.dateFin || ""
  };
}

function compterParEtablissement(violations) {
  const compteurs = {};
  violations.forEach((violation) => {
    const cle = String(
      violation.etablissement_id ?? violation.etablissement_nom
    );
    if (!compteurs[cle]) {
      compteurs[cle] = {
        id: violation.etablissement_id ?? null,
        nom: violation.etablissement_nom || "Etablissement inconnu",
        nombre: 0
      };
    }
    compteurs[cle].nombre += 1;
  });
  return Object.values(compteurs);
}

function trierResultats(compteurs) {
  return [...compteurs].sort((gauche, droite) => {
    if (droite.nombre !== gauche.nombre) {
      return droite.nombre - gauche.nombre;
    }
    return gauche.nom.localeCompare(droite.nom, "fr");
  });
}

function creerBoutonAction(libelle, classes) {
  const bouton = document.createElement("button");
  bouton.type = "button";
  bouton.className = "btn btn-sm " + classes;
  bouton.textContent = libelle;
  return bouton;
}

function confirmerSuppression(nom) {
  const message = "Supprimer toutes les contraventions pour " + nom + " ?";
  if (typeof window === "undefined" || typeof window.confirm !== "function") {
    return true;
  }
  return window.confirm(message);
}

function encoderBase64(texte) {
  if (typeof btoa === "function") {
    return btoa(texte);
  }
  if (typeof Buffer !== "undefined") {
    return Buffer.from(texte, "utf-8").toString("base64");
  }
  throw new Error("Encodage Basic Auth indisponible.");
}

function lireIdentifiantsD3(elements) {
  return {
    username: elements.authUsername ? elements.authUsername.value.trim() : "",
    password: elements.authPassword ? elements.authPassword.value : ""
  };
}

function validerIdentifiantsD3(auth) {
  if (!auth.username || !auth.password) {
    return "Les identifiants D4 sont obligatoires pour cette action.";
  }
  return "";
}

function creerHeaderAuth(auth) {
  return "Basic " + encoderBase64(auth.username + ":" + auth.password);
}

async function modifierContrevenant(id, nom, auth) {
  const response = await fetch("/api/contrevenants/" + String(id), {
    method: "PUT",
    headers: {
      Authorization: creerHeaderAuth(auth),
      "Content-Type": "application/json"
    },
    body: JSON.stringify({nom})
  });
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La modification du contrevenant a echoue."
    ));
  }
  return response.json();
}

async function supprimerContrevenant(id, auth) {
  const response = await fetch("/api/contrevenants/" + String(id), {
    method: "DELETE",
    headers: {Authorization: creerHeaderAuth(auth)}
  });
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La suppression du contrevenant a echoue."
    ));
  }
  return response.json();
}

async function actualiserResultatsDates(elements) {
  const intervalle = lireIntervalleRecherche(elements);
  const violations = await chargerContraventions(
    intervalle.dateDebut, intervalle.dateFin
  );
  afficherTableau(
    elements, violations, intervalle.dateDebut, intervalle.dateFin
  );
  return violations;
}

async function gererEditionContrevenant(event, elements, resultat, input) {
  event.preventDefault();
  const auth = lireIdentifiantsD3(elements);
  const nouveauNom = input.value.trim();
  effacerMessage(elements);
  const erreurAuth = validerIdentifiantsD3(auth);
  if (erreurAuth) {
    afficherMessage(elements, erreurAuth, "danger");
    return;
  }
  if (!nouveauNom) {
    afficherMessage(elements, "Le nouveau nom est obligatoire.", "danger");
    return;
  }
  afficherMessage(elements, "Modification en cours...", "secondary");
  try {
    const reponse = await modifierContrevenant(resultat.id, nouveauNom, auth);
    await actualiserResultatsDates(elements);
    afficherMessage(
      elements,
      "Nom modifie: " + reponse.nouveau_nom + ".",
      "success"
    );
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

async function gererSuppressionContrevenant(elements, resultat) {
  const auth = lireIdentifiantsD3(elements);
  if (!confirmerSuppression(resultat.nom)) {
    return;
  }
  effacerMessage(elements);
  const erreurAuth = validerIdentifiantsD3(auth);
  if (erreurAuth) {
    afficherMessage(elements, erreurAuth, "danger");
    return;
  }
  afficherMessage(elements, "Suppression en cours...", "secondary");
  try {
    const reponse = await supprimerContrevenant(resultat.id, auth);
    await actualiserResultatsDates(elements);
    afficherMessage(
      elements,
      reponse.contraventions_supprimees +
        " contravention(s) supprimee(s) pour " +
        reponse.nom +
        ".",
      "success"
    );
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

function creerFormulaireEdition(elements, resultat) {
  const formulaire = document.createElement("form");
  const input = document.createElement("input");
  const enregistrer = creerBoutonAction("Enregistrer", "btn-dark");
  const annuler = creerBoutonAction("Annuler", "btn-outline-secondary");
  formulaire.className = "inline-edit-form";
  formulaire.hidden = true;
  enregistrer.type = "submit";
  input.className = "form-control form-control-sm inline-edit-input";
  input.type = "text";
  input.value = resultat.nom;
  annuler.addEventListener("click", () => {
    formulaire.hidden = true;
  });
  formulaire.addEventListener("submit", (event) => {
    return gererEditionContrevenant(event, elements, resultat, input);
  });
  formulaire.append(input, enregistrer, annuler);
  return formulaire;
}

function formaterValeur(valeur, remplacement) {
  if (valeur === null || valeur === undefined || valeur === "") {
    return remplacement;
  }
  return String(valeur);
}

function formaterMontant(valeur) {
  const nombre = Number(valeur);
  if (!Number.isFinite(nombre)) {
    return "Montant non precise";
  }
  return nombre.toLocaleString("fr-CA", {
    style: "currency",
    currency: "CAD"
  });
}

function creerMetaChip(texte, classes) {
  const chip = document.createElement("span");
  chip.className = "meta-chip" + (classes ? " " + classes : "");
  chip.textContent = texte;
  return chip;
}

function creerMetaCard(libelle, valeur) {
  const carte = document.createElement("div");
  const etiquette = document.createElement("span");
  const contenu = document.createElement("strong");
  carte.className = "meta-card";
  etiquette.className = "meta-label";
  etiquette.textContent = libelle;
  contenu.textContent = valeur;
  carte.append(etiquette, contenu);
  return carte;
}

function creerTexteSecondaire(texte) {
  const ligne = document.createElement("div");
  ligne.className = "table-secondary";
  ligne.textContent = texte;
  return ligne;
}

function creerEtatVide(titre, message) {
  const bloc = document.createElement("div");
  const etiquette = document.createElement("p");
  const entete = document.createElement("h4");
  const texte = document.createElement("p");
  bloc.className = "empty-state";
  etiquette.className = "eyebrow mb-2";
  etiquette.textContent = "Aucun resultat";
  entete.className = "h4 mb-2";
  entete.textContent = titre;
  texte.className = "mb-0 text-secondary";
  texte.textContent = message;
  bloc.append(etiquette, entete, texte);
  return bloc;
}

function creerLigneVide(colspan, titre, message) {
  const ligne = document.createElement("tr");
  const cellule = document.createElement("td");
  cellule.colSpan = colspan;
  cellule.appendChild(creerEtatVide(titre, message));
  ligne.appendChild(cellule);
  return ligne;
}

function creerCelluleActions(elements, resultat) {
  const cellule = document.createElement("div");
  if (!resultat.id) {
    cellule.className = "action-note";
    cellule.textContent = "Actions indisponibles pour cet element.";
    return cellule;
  }
  const groupe = document.createElement("div");
  const modifier = creerBoutonAction("Modifier", "btn-outline-dark me-2");
  const supprimer = creerBoutonAction("Supprimer", "btn-outline-danger");
  const formulaire = creerFormulaireEdition(elements, resultat);
  cellule.className = "result-actions";
  groupe.className = "action-row";
  modifier.addEventListener("click", () => {
    formulaire.hidden = !formulaire.hidden;
  });
  supprimer.addEventListener("click", () => {
    return gererSuppressionContrevenant(elements, resultat);
  });
  groupe.append(modifier, supprimer);
  cellule.append(groupe, formulaire);
  return cellule;
}

function creerLigneResultat(elements, resultat, index) {
  const ligne = document.createElement("tr");
  const celluleRang = document.createElement("td");
  const celluleNom = document.createElement("td");
  const celluleNombre = document.createElement("td");
  const celluleActions = document.createElement("td");
  const pileNom = document.createElement("div");
  const rang = document.createElement("span");
  const titre = document.createElement("h4");
  const texte = document.createElement("p");
  const badge = document.createElement("span");
  pileNom.className = "table-stack";
  celluleRang.className = "table-rank";
  celluleNombre.className = "table-count";
  rang.className = "rank-index";
  rang.textContent = "#" + String(index + 1);
  titre.className = "table-primary";
  titre.textContent = resultat.nom;
  texte.className = "table-secondary";
  texte.textContent = "Etablissement classe sur la periode selectionnee.";
  badge.className = "count-pill";
  badge.textContent = String(resultat.nombre) + " contravention(s)";
  pileNom.append(titre, texte);
  celluleRang.appendChild(rang);
  celluleNom.appendChild(pileNom);
  celluleNombre.appendChild(badge);
  celluleActions.appendChild(creerCelluleActions(elements, resultat));
  ligne.append(celluleRang, celluleNom, celluleNombre, celluleActions);
  return ligne;
}

function afficherTableau(elements, violations, dateDebut, dateFin) {
  const lignes = trierResultats(compterParEtablissement(violations));
  viderElement(elements.corps);
  if (!lignes.length) {
    elements.corps.appendChild(creerLigneVide(
      4,
      "Aucune contravention sur cette periode.",
      "Essayez une plage de dates plus large pour faire apparaitre un classement."
    ));
  }
  lignes.forEach((resultat, index) => {
    elements.corps.appendChild(creerLigneResultat(elements, resultat, index));
  });
  elements.resultats.hidden = false;
  elements.resultats.classList.remove("d-none");
  elements.resume.textContent =
    lignes.length +
    " etablissement(s) classes, " +
    violations.length +
    " contravention(s) observee(s) entre " +
    dateDebut +
    " et " +
    dateFin +
    ".";
}

async function lireErreur(response, messageParDefaut) {
  try {
    const donnees = await response.json();
    if (donnees.details && donnees.details[0]) {
      return donnees.details[0].message;
    }
    return donnees.erreur || messageParDefaut;
  } catch (error) {
    return messageParDefaut;
  }
}

async function chargerContraventions(dateDebut, dateFin) {
  const params = new URLSearchParams({du: dateDebut, au: dateFin});
  const response = await fetch("/contrevenants?" + params.toString());
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La recherche par dates a echoue."
    ));
  }
  return response.json();
}

async function chargerNomsEtablissements() {
  const response = await fetch("/api/etablissements/noms");
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "Le chargement des etablissements a echoue."
    ));
  }
  return response.json();
}

async function chargerViolationsEtablissement(nom) {
  const url = "/api/etablissement/" + encodeURIComponent(nom);
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La recherche par etablissement a echoue."
    ));
  }
  return response.json();
}

async function creerInspection(payload) {
  const response = await fetch("/api/inspections", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    throw new Error(await lireErreurInspection(response));
  }
  return response.json();
}

async function creerUtilisateur(payload) {
  const response = await fetch("/api/utilisateurs", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La creation du profil a echoue."
    ));
  }
  return response.json();
}

async function ajouterSurveillance(payload) {
  const response = await fetch("/api/surveillances", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La creation de la surveillance a echoue."
    ));
  }
  return response.json();
}

async function retirerSurveillance(surveillanceId) {
  const response = await fetch(
    "/api/surveillance/" + String(surveillanceId),
    {method: "DELETE"}
  );
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La suppression de la surveillance a echoue."
    ));
  }
}

async function retirerSurveillanceParToken(
  surveillanceId, token, etablissement
) {
  const params = new URLSearchParams({token, etablissement});
  const response = await fetch(
    "/api/surveillance/" + String(surveillanceId) + "?" + params.toString(),
    {method: "DELETE"}
  );
  if (!response.ok) {
    throw new Error(await lireErreur(
      response, "La suppression de la surveillance a echoue."
    ));
  }
}

async function gererSoumission(event, elements) {
  const dateDebut = elements.dateDebut.value;
  const dateFin = elements.dateFin.value;
  event.preventDefault();
  masquerResultats(elements);
  effacerMessage(elements);
  const erreur = validerDates(dateDebut, dateFin);
  if (erreur) {
    afficherMessage(elements, erreur, "danger");
    return;
  }
  memoriserIntervalleRecherche(elements, dateDebut, dateFin);
  afficherMessage(elements, "Chargement des resultats...", "secondary");
  try {
    await actualiserResultatsDates(elements);
    effacerMessage(elements);
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

async function lireErreurInspection(response) {
  try {
    const donnees = await response.json();
    if (donnees.details && donnees.details[0]) {
      return donnees.details[0].message;
    }
    return donnees.erreur || "La creation de la demande a echoue.";
  } catch (error) {
    return "La creation de la demande a echoue.";
  }
}

function initialiserRechercheDates() {
  const elements = obtenirElementsRechercheDates();
  if (!elements.form) {
    return;
  }
  masquerResultats(elements);
  elements.form.addEventListener("submit", (event) => {
    return gererSoumission(event, elements);
  });
}

function lirePayloadPlainte(elements) {
  return {
    nom_etablissement: elements.nomEtablissement.value.trim(),
    adresse: elements.adresse.value.trim(),
    ville: elements.ville.value.trim(),
    date_visite: elements.dateVisite.value.trim(),
    nom_client: elements.nomClient.value.trim(),
    prenom_client: elements.prenomClient.value.trim(),
    description: elements.description.value.trim()
  };
}

function validerPlainte(payload) {
  const valeurs = Object.values(payload);
  if (valeurs.some((valeur) => !valeur)) {
    return "Tous les champs du formulaire sont obligatoires.";
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(payload.date_visite)) {
    return "La date de visite doit respecter le format YYYY-MM-DD.";
  }
  return "";
}

function afficherConfirmationPlainte(elements, resultat) {
  const message =
    "Demande creee pour " + resultat.nom_etablissement + ".";
  elements.form.reset();
  afficherMessage(elements, message, "success");
}

async function gererSoumissionPlainte(event, elements) {
  const payload = lirePayloadPlainte(elements);
  event.preventDefault();
  effacerMessage(elements);
  const erreur = validerPlainte(payload);
  if (erreur) {
    afficherMessage(elements, erreur, "danger");
    return;
  }
  afficherMessage(elements, "Envoi de la demande...", "secondary");
  try {
    const resultat = await creerInspection(payload);
    afficherConfirmationPlainte(elements, resultat);
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

function initialiserPlainte() {
  const elements = obtenirElementsPlainte();
  if (!elements.form) {
    return;
  }
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionPlainte(event, elements);
  });
}

function lireListeSurveillances(valeur) {
  return valeur
    .split(/\r?\n/)
    .map((nom) => nom.trim())
    .filter(Boolean);
}

function lireSelectionSurveillances(select) {
  if (!select) {
    return [];
  }
  return Array.from(select.selectedOptions).map((option) => option.value);
}

function validerCourriel(courriel) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(courriel);
}

function lirePayloadInscription(elements) {
  return {
    nom_complet: elements.nomComplet.value.trim(),
    courriel: elements.courriel.value.trim(),
    mot_de_passe: elements.motDePasse.value,
    etablissements_surveilles: lireSelectionSurveillances(
      elements.etablissements
    )
  };
}

function validerInscription(payload) {
  if (!payload.nom_complet || !payload.courriel || !payload.mot_de_passe) {
    return "Nom complet, courriel et mot de passe sont obligatoires.";
  }
  if (!validerCourriel(payload.courriel)) {
    return "Le courriel doit etre valide.";
  }
  if (payload.mot_de_passe.length < 8) {
    return "Le mot de passe doit contenir au moins 8 caracteres.";
  }
  return "";
}

function afficherConfirmationInscription(elements, utilisateur) {
  const message =
    "Compte cree pour " +
    utilisateur.nom_complet +
    ". Redirection vers la connexion...";
  elements.form.reset();
  afficherMessage(elements, message, "success");
  window.setTimeout(() => {
    window.location.assign("/connexion");
  }, 1200);
}

async function gererSoumissionInscription(event, elements) {
  const payload = lirePayloadInscription(elements);
  event.preventDefault();
  effacerMessage(elements);
  const erreur = validerInscription(payload);
  if (erreur) {
    afficherMessage(elements, erreur, "danger");
    return;
  }
  afficherMessage(elements, "Creation du compte...", "secondary");
  try {
    const utilisateur = await creerUtilisateur(payload);
    afficherConfirmationInscription(elements, utilisateur);
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

function initialiserInscription() {
  const elements = obtenirElementsInscription();
  if (!elements.form) {
    return;
  }
  chargerNomsEtablissements()
    .then((noms) => remplirListeInscription(elements, noms))
    .catch((error) => afficherMessage(elements, error.message, "danger"));
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionInscription(event, elements);
  });
}

function validerConnexion(elements) {
  const courriel = elements.courriel.value.trim();
  const motDePasse = elements.motDePasse.value;
  if (!courriel || !motDePasse) {
    return "Le courriel et le mot de passe sont obligatoires.";
  }
  if (!validerCourriel(courriel)) {
    return "Le courriel doit etre valide.";
  }
  return "";
}

function gererSoumissionConnexion(event, elements) {
  effacerMessage(elements);
  const erreur = validerConnexion(elements);
  if (!erreur) {
    return;
  }
  event.preventDefault();
  afficherMessage(elements, erreur, "danger");
}

function initialiserConnexion() {
  const elements = obtenirElementsConnexion();
  if (!elements.form) {
    return;
  }
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionConnexion(event, elements);
  });
}

function remplirDatalistSurveillances(elements, noms) {
  viderElement(elements.datalist);
  noms.forEach((nom) => {
    const option = document.createElement("option");
    option.value = nom;
    elements.datalist.appendChild(option);
  });
}

function remplirListeInscription(elements, noms) {
  viderElement(elements.etablissements);
  noms.forEach((nom) => {
    const option = document.createElement("option");
    option.value = nom;
    option.textContent = nom;
    elements.etablissements.appendChild(option);
  });
}

function creerElementSurveillance(surveillance) {
  const item = document.createElement("li");
  const nom = document.createElement("span");
  const bouton = document.createElement("button");
  item.className = "watchlist-item";
  item.dataset.surveillanceId = String(surveillance.id);
  nom.className = "watchlist-name";
  nom.textContent = surveillance.nom_etablissement;
  bouton.className = "btn btn-outline-danger btn-sm watchlist-remove";
  bouton.dataset.surveillanceId = String(surveillance.id);
  bouton.type = "button";
  bouton.textContent = "Retirer";
  item.append(nom, bouton);
  return item;
}

function actualiserEtatVideSurveillances(elements) {
  const vide = elements.liste.children.length === 0;
  elements.vide.classList.toggle("d-none", !vide);
}

function surveillerDoublon(elements, nom) {
  const cibles = elements.liste.querySelectorAll(".watchlist-name");
  return Array.from(cibles).some((element) => {
    return element.textContent.trim().toLowerCase() === nom.toLowerCase();
  });
}

function ajouterElementSurveillance(elements, surveillance) {
  elements.liste.appendChild(creerElementSurveillance(surveillance));
  actualiserEtatVideSurveillances(elements);
}

function retirerElementSurveillance(elements, surveillanceId) {
  const selecteur = '[data-surveillance-id="' + String(surveillanceId) + '"]';
  const element = elements.liste.querySelector(selecteur);
  if (element) {
    element.remove();
  }
  actualiserEtatVideSurveillances(elements);
}

function validerAjoutSurveillance(elements) {
  const nom = elements.input.value.trim();
  if (!nom) {
    return "Le nom de l'etablissement est obligatoire.";
  }
  if (surveillerDoublon(elements, nom)) {
    return "Cet etablissement est deja present dans votre liste.";
  }
  return "";
}

function redirigerConnexion(message) {
  if (message !== "Connexion requise.") {
    return false;
  }
  window.location.assign("/connexion");
  return true;
}

async function gererSoumissionSurveillance(event, elements) {
  const nom = elements.input.value.trim();
  event.preventDefault();
  effacerMessage(elements);
  const erreur = validerAjoutSurveillance(elements);
  if (erreur) {
    afficherMessage(elements, erreur, "danger");
    return;
  }
  afficherMessage(elements, "Ajout en cours...", "secondary");
  try {
    const surveillance = await ajouterSurveillance({nom_etablissement: nom});
    elements.input.value = "";
    ajouterElementSurveillance(elements, surveillance);
    afficherMessage(elements, "Etablissement ajoute a la surveillance.", "success");
  } catch (error) {
    if (!redirigerConnexion(error.message)) {
      afficherMessage(elements, error.message, "danger");
    }
  }
}

async function gererRetraitSurveillance(event, elements) {
  const bouton = event.target.closest(".watchlist-remove");
  if (!bouton) {
    return;
  }
  effacerMessage(elements);
  afficherMessage(elements, "Suppression en cours...", "secondary");
  try {
    await retirerSurveillance(bouton.dataset.surveillanceId);
    retirerElementSurveillance(elements, bouton.dataset.surveillanceId);
    afficherMessage(elements, "Etablissement retire de la surveillance.", "success");
  } catch (error) {
    if (!redirigerConnexion(error.message)) {
      afficherMessage(elements, error.message, "danger");
    }
  }
}

function validerPhotoProfil(elements) {
  const fichier = elements.photoInput.files[0];
  if (!fichier) {
    return "Choisissez une image JPG ou PNG.";
  }
  if (!["image/jpeg", "image/png"].includes(fichier.type)) {
    return "La photo doit etre au format JPG ou PNG.";
  }
  return "";
}

function initialiserPhotoProfil(elements) {
  const contexte = {feedback: elements.photoFeedback};
  if (!elements.photoForm || !elements.photoInput) {
    return;
  }
  elements.photoForm.addEventListener("submit", (event) => {
    effacerMessage(contexte);
    const erreur = validerPhotoProfil(elements);
    if (!erreur) {
      return;
    }
    event.preventDefault();
    afficherMessage(contexte, erreur, "danger");
  });
}

function initialiserProfil() {
  const elements = obtenirElementsProfil();
  if (!elements.form) {
    initialiserPhotoProfil(elements);
    return;
  }
  actualiserEtatVideSurveillances(elements);
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionSurveillance(event, elements);
  });
  elements.liste.addEventListener("click", (event) => {
    return gererRetraitSurveillance(event, elements);
  });
  chargerNomsEtablissements()
    .then((noms) => remplirDatalistSurveillances(elements, noms))
    .catch((error) => afficherMessage(elements, error.message, "danger"));
  initialiserPhotoProfil(elements);
}

function lireContexteDesabonnement(elements) {
  return {
    surveillanceId: elements.panel.dataset.surveillanceId,
    token: elements.panel.dataset.token || "",
    etablissement: elements.panel.dataset.etablissement || ""
  };
}

function marquerDesabonnementReussi(elements) {
  if (elements.form) {
    elements.form.hidden = true;
  }
  if (elements.bouton) {
    elements.bouton.disabled = true;
  }
}

async function gererSoumissionDesabonnement(event, elements) {
  const contexte = lireContexteDesabonnement(elements);
  event.preventDefault();
  effacerMessage(elements);
  afficherMessage(elements, "Suppression en cours...", "secondary");
  try {
    await retirerSurveillanceParToken(
      contexte.surveillanceId, contexte.token, contexte.etablissement
    );
    marquerDesabonnementReussi(elements);
    afficherMessage(elements, "Etablissement retire de la surveillance.", "success");
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

function initialiserDesabonnement() {
  const elements = obtenirElementsDesabonnement();
  if (!elements.panel || !elements.form) {
    return;
  }
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionDesabonnement(event, elements);
  });
}

function reinitialiserSelect(elements, texte) {
  const option = document.createElement("option");
  option.value = "";
  option.textContent = texte;
  viderElement(elements.select);
  elements.select.appendChild(option);
}

function remplirSelectEtablissements(elements, noms) {
  reinitialiserSelect(elements, "Choisissez un etablissement");
  noms.forEach((nom) => {
    const option = document.createElement("option");
    option.value = nom;
    option.textContent = nom;
    elements.select.appendChild(option);
  });
  elements.select.disabled = false;
}

function creerLigneViolation(violation) {
  const ligne = document.createElement("tr");
  const celluleDate = document.createElement("td");
  const celluleInfraction = document.createElement("td");
  const celluleAdresse = document.createElement("td");
  const celluleStatut = document.createElement("td");
  const celluleMontant = document.createElement("td");
  const celluleRef = document.createElement("td");
  const pileInfraction = document.createElement("div");
  const pileAdresse = document.createElement("div");
  const pileStatut = document.createElement("div");
  const titre = document.createElement("h4");
  const description = document.createElement("p");
  celluleDate.textContent = formaterValeur(violation.date, "Date inconnue");
  celluleDate.className = "table-value";
  pileInfraction.className = "table-stack";
  pileAdresse.className = "table-stack";
  pileStatut.className = "chip-stack";
  titre.className = "table-primary";
  titre.textContent = formaterValeur(
    violation.etablissement_nom, "Etablissement inconnu"
  );
  description.className = "table-secondary";
  description.textContent = formaterValeur(
    violation.description, "Description non precisee."
  );
  pileInfraction.append(titre, description);
  pileAdresse.append(
    creerTexteSecondaire(formaterValeur(violation.adresse, "Adresse non precisee")),
    creerTexteSecondaire(
      formaterValeur(violation.proprietaire, "Proprietaire non precise")
    ),
    creerTexteSecondaire(formaterValeur(violation.ville, "Ville non precisee"))
  );
  pileStatut.append(
    creerMetaChip(formaterValeur(violation.statut, "Statut non precise")),
    creerMetaChip(formaterValeur(violation.categorie, "Categorie non precisee"))
  );
  celluleInfraction.appendChild(pileInfraction);
  celluleAdresse.appendChild(pileAdresse);
  celluleStatut.appendChild(pileStatut);
  celluleMontant.className = "table-value";
  celluleMontant.textContent = formaterMontant(violation.montant);
  celluleRef.append(
    creerTexteSecondaire("ID: " + formaterValeur(violation.id, "Non precise")),
    creerTexteSecondaire(
      "Poursuite: " + formaterValeur(violation.id_poursuite, "Non precisee")
    ),
    creerTexteSecondaire(
      "Business: " + formaterValeur(violation.business_id, "Non precise")
    )
  );
  ligne.append(
    celluleDate,
    celluleInfraction,
    celluleAdresse,
    celluleStatut,
    celluleMontant,
    celluleRef
  );
  return ligne;
}

function afficherViolations(elements, nom, violations) {
  viderElement(elements.corps);
  if (!violations.length) {
    elements.corps.appendChild(creerLigneVide(
      6,
      "Aucune infraction trouvee.",
      "Cet etablissement ne contient aucune contravention a afficher."
    ));
  }
  violations.forEach((violation) => {
    elements.corps.appendChild(creerLigneViolation(violation));
  });
  elements.resultats.hidden = false;
  elements.resultats.classList.remove("d-none");
  elements.resume.textContent =
    violations.length + " infraction(s) affichee(s) pour " + nom + ".";
}

function masquerViolationsEtablissement(elements) {
  masquerResultats(elements);
}

async function chargerListeEtablissements(elements) {
  reinitialiserSelect(elements, "Chargement des etablissements...");
  elements.select.disabled = true;
  try {
    const noms = await chargerNomsEtablissements();
    remplirSelectEtablissements(elements, noms);
    effacerMessage(elements);
  } catch (error) {
    reinitialiserSelect(elements, "Chargement impossible");
    afficherMessage(elements, error.message, "danger");
  }
}

async function gererSoumissionEtablissement(event, elements) {
  const nom = elements.select.value;
  event.preventDefault();
  masquerViolationsEtablissement(elements);
  effacerMessage(elements);
  if (!nom) {
    afficherMessage(elements, "Choisissez un etablissement.", "danger");
    return;
  }
  afficherMessage(elements, "Chargement des infractions...", "secondary");
  try {
    const violations = await chargerViolationsEtablissement(nom);
    effacerMessage(elements);
    afficherViolations(elements, nom, violations);
  } catch (error) {
    afficherMessage(elements, error.message, "danger");
  }
}

function initialiserRechercheEtablissement() {
  const elements = obtenirElementsRechercheEtablissement();
  if (!elements.form) {
    return Promise.resolve();
  }
  masquerViolationsEtablissement(elements);
  elements.form.addEventListener("submit", (event) => {
    return gererSoumissionEtablissement(event, elements);
  });
  return chargerListeEtablissements(elements);
}

function initialiserPage() {
  if (typeof document === "undefined") {
    return;
  }
  ajouterClasseJs();
  initialiserInscription();
  initialiserConnexion();
  initialiserRechercheDates();
  initialiserRechercheEtablissement();
  initialiserPlainte();
  initialiserProfil();
  initialiserDesabonnement();
}

if (typeof document !== "undefined" && document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initialiserPage);
} else {
  initialiserPage();
}

if (typeof module !== "undefined") {
  module.exports = {
    actualiserResultatsDates,
    ajouterSurveillance,
    ajouterElementSurveillance,
    afficherConfirmationInscription,
    compterParEtablissement,
    chargerListeEtablissements,
    confirmerSuppression,
    creerUtilisateur,
    creerHeaderAuth,
    creerInspection,
    creerLigneViolation,
    gererSoumissionInscription,
    gererSoumissionConnexion,
    gererEditionContrevenant,
    gererSoumissionEtablissement,
    gererSuppressionContrevenant,
    gererSoumissionPlainte,
    gererSoumission,
    gererSoumissionSurveillance,
    initialiserPage,
    initialiserConnexion,
    initialiserInscription,
    initialiserPlainte,
    initialiserProfil,
    initialiserDesabonnement,
    initialiserRechercheEtablissement,
    initialiserRechercheDates,
    lireIdentifiantsD3,
    lireContexteDesabonnement,
    lirePayloadInscription,
    modifierContrevenant,
    retirerSurveillance,
    retirerSurveillanceParToken,
    validerConnexion,
    supprimerContrevenant,
    trierResultats,
    validerDates,
    validerIdentifiantsD3,
    validerInscription,
    validerPhotoProfil,
    validerPlainte
  };
}
