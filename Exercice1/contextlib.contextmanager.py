from contextlib import contextmanager
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@contextmanager
def temp_file(filename: str = "temp.txt", suppress_errors: bool = False):
    path = Path(filename)
    logger.info("[contextmanager] Ouverture de '%s'.", path)
    f = path.open("w", encoding="utf-8")
    try:
        yield f
    except Exception as exc:
        logger.error("[contextmanager] Erreur dans le bloc with : %s", exc)
        if not suppress_errors:
            raise
    finally:
        if not f.closed:
            f.close()
        path.unlink(missing_ok=True)
        logger.info("[contextmanager] Fermeture et suppression de '%s'.", path)


if __name__ == "__main__":
    with temp_file("temp_cm.txt") as f:
        f.write("Autre test\n")

    with temp_file("temp_cm_err.txt", suppress_errors=True) as f:
        f.write("Ligne avant échec\n")
        raise ValueError("Valeur invalide simulée")

    print("Reprise normale après temp_file avec suppress_errors=True.")