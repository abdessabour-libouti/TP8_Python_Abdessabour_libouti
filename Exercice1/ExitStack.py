from contextlib import ExitStack
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ConnexionServiceSimulee:
    """Exemple de connexion réseau ou base de données gérée comme ressource."""

    def __init__(self, cible: str):
        self.cible = cible
        self.connecte = False

    def ouvrir(self):
        self.connecte = True
        logger.info("Connexion établie vers '%s'.", self.cible)
        return self

    def fermer(self):
        if self.connecte:
            self.connecte = False
            logger.info("Connexion fermée proprement pour '%s'.", self.cible)

    def executer(self, requete: str):
        if not self.connecte:
            raise ConnectionError("Connexion fermée.")
        logger.info("Exécution sur '%s' : %s", self.cible, requete)


def traiter_ressources(paths: list[str], cible_db: str = "db://localhost:5432/audit", provoquer_erreur: bool = False):
    with ExitStack() as stack:
        db = stack.callback(ConnexionServiceSimulee(cible_db).ouvrir().fermer)
        files = []

        for p in paths:
            chemin = Path(p)
            logger.info("Ouverture de '%s' via ExitStack.", chemin)
            f = stack.enter_context(chemin.open("w", encoding="utf-8"))
            files.append(f)

        for f in files:
            f.write("test\n")

        db.executer("INSERT INTO logs VALUES ('OK')")

        if provoquer_erreur:
            raise RuntimeError("Erreur inattendue après ouverture des fichiers et connexion")


if __name__ == "__main__":
    fichiers = ["a.txt", "b.txt", "c.txt"]
    traiter_ressources(fichiers)

    try:
        traiter_ressources(fichiers, provoquer_erreur=True)
    except RuntimeError as e:
        print(f"Exception attrapée à l'appelant après nettoyage complet : {e}")

    # Nettoyage des fichiers de démonstration si souhaité
    for p in fichiers:
        Path(p).unlink(missing_ok=True)