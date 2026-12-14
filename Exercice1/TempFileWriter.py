from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class TempFileWriter:
    def __init__(self, filename: str = "temp.txt", suppress_errors: bool = False):
        self.filepath = Path(filename)
        self.suppress_errors = suppress_errors
        self.f = None

    def __enter__(self):
        logger.info("Ouverture du fichier temporaire '%s'.", self.filepath)
        self.f = self.filepath.open("w", encoding="utf-8")
        return self.f

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.f is not None and not self.f.closed:
            self.f.close()
        self.filepath.unlink(missing_ok=True)
        logger.info("Fermeture et suppression du fichier temporaire '%s'.", self.filepath)

        if exc_type is not None:
            logger.error("Exception interceptée dans le bloc with : %s (%s)", exc_type.__name__, exc_val)
            # Retourner True permet de reprendre l'exécution après le bloc with
            return self.suppress_errors
        return False


if __name__ == "__main__":
    with TempFileWriter("temp.txt") as f:
        f.write("Contenu temporaire\n")

    # Exemple de reprise sur exception (suppress_errors=True)
    with TempFileWriter("temp_err.txt", suppress_errors=True) as f:
        f.write("Avant erreur\n")
        raise RuntimeError("Erreur simulée pendant l'écriture")

    print("Exécution reprise après le bloc with malgré l'exception.")