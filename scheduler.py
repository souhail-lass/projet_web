"""Planification APScheduler pour l'importation quotidienne."""

import atexit

from apscheduler.schedulers.background import BackgroundScheduler

from import_data import main as importer_donnees


def executer_importation():
    """Execute la meme logique d'importation que le script A1."""
    return importer_donnees()


def creer_planificateur():
    """Cree un BackgroundScheduler avec un job quotidien a minuit."""
    planificateur = BackgroundScheduler()
    planificateur.add_job(
        executer_importation,
        "cron",
        hour=0,
        minute=0,
        id="importation-quotidienne",
        replace_existing=True,
    )
    return planificateur


def arreter_planificateur(planificateur):
    """Arrete le planificateur si un job est en cours d'execution."""
    if planificateur and planificateur.running:
        planificateur.shutdown(wait=False)


def demarrer_planificateur(app):
    """Demarre le planificateur et enregistre son arret propre."""
    planificateur = creer_planificateur()
    message = "Planificateur APScheduler initialise."
    planificateur.start()
    print(message)
    app.logger.warning(message)
    atexit.register(arreter_planificateur, planificateur)
    return planificateur
