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

function creerCelluleActions(elements, resultat) {
  const cellule = document.createElement("td");
  if (!resultat.id) {
    cellule.textContent = "Actions indisponibles";
    return cellule;
  }
  const modifier = creerBoutonAction("Modifier", "btn-outline-dark me-2");
  const supprimer = creerBoutonAction("Supprimer", "btn-outline-danger");
  const formulaire = creerFormulaireEdition(elements, resultat);
  cellule.className = "action-cell";
  modifier.addEventListener("click", () => {
    formulaire.hidden = !formulaire.hidden;
  });
  supprimer.addEventListener("click", () => {
    return gererSuppressionContrevenant(elements, resultat);
  });
  cellule.append(modifier, supprimer, formulaire);
  return cellule;
}

function creerLigneResultat(elements, resultat) {
  const ligne = document.createElement("tr");
  const celluleNom = document.createElement("td");
  const celluleNombre = document.createElement("td");
  celluleNom.textContent = resultat.nom;
  celluleNombre.textContent = String(resultat.nombre);
  ligne.appendChild(celluleNom);
  ligne.appendChild(celluleNombre);
  ligne.appendChild(creerCelluleActions(elements, resultat));
  return ligne;
}

function afficherTableau(elements, violations, dateDebut, dateFin) {
  const lignes = trierResultats(compterParEtablissement(violations));
  viderElement(elements.corps);
  lignes.forEach((resultat) => {
    elements.corps.appendChild(creerLigneResultat(elements, resultat));
  });
  elements.resultats.hidden = false;
  elements.resultats.classList.remove("d-none");
  elements.resume.textContent =
    violations.length +
    " contravention(s) entre " +
    dateDebut +
    " et " +
    dateFin +
    ".";
}

async function lireErreur(response, messageParDefaut) {
  try {
    const donnees = await response.json();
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
  CHAMPS_VIOLATION.forEach((champ) => {
    const cellule = document.createElement("td");
    cellule.textContent = String(violation[champ] ?? "");
    if (champ === "description") {
      cellule.className = "description-cell";
    }
    ligne.appendChild(cellule);
  });
  return ligne;
}

function afficherViolations(elements, nom, violations) {
  viderElement(elements.corps);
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
  initialiserRechercheDates();
  initialiserRechercheEtablissement();
  initialiserPlainte();
}

if (typeof document !== "undefined" && document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initialiserPage);
} else {
  initialiserPage();
}

if (typeof module !== "undefined") {
  module.exports = {
    actualiserResultatsDates,
    compterParEtablissement,
    chargerListeEtablissements,
    confirmerSuppression,
    creerHeaderAuth,
    creerInspection,
    creerLigneViolation,
    gererEditionContrevenant,
    gererSoumissionEtablissement,
    gererSuppressionContrevenant,
    gererSoumissionPlainte,
    gererSoumission,
    initialiserPage,
    initialiserPlainte,
    initialiserRechercheEtablissement,
    initialiserRechercheDates,
    lireIdentifiantsD3,
    modifierContrevenant,
    supprimerContrevenant,
    trierResultats,
    validerDates,
    validerIdentifiantsD3,
    validerPlainte
  };
}
