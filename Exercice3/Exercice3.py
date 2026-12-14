from contextlib import ExitStack
import csv
from datetime import datetime


class BatchProcessor:
    """Gestionnaire de contexte pour traiter un fichier CSV d'opérations avec journalisation."""

    def __init__(self, csv_path: str, log_path: str = "journal.log", delimiter: str = ";"):
        self.csv_path = csv_path
        self.log_path = log_path
        self.delimiter = delimiter
        self._stack = ExitStack()
        self.csv_file = None
        self.log_file = None
        self.reader = None

    def _timestamp(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

    def _ecrire_journal(self, message: str) -> None:
        ligne = f"[{self._timestamp()}] {message}\n"
        if self.log_file is not None and not self.log_file.closed:
            try:
                self.log_file.write(ligne)
                self.log_file.flush()
            except OSError as err:
                print(f"[Avertissement journal] Impossible d'écrire dans '{self.log_path}' : {err}")

    def __enter__(self) -> "BatchProcessor":
        try:
            self.log_file = self._stack.enter_context(
                open(self.log_path, mode="a", encoding="utf-8")
            )
        except OSError as err:
            self._stack.close()
            raise OSError(f"Impossible d'ouvrir le fichier journal '{self.log_path}' : {err}") from err

        self._ecrire_journal(f"DEBUT traitement batch | Source CSV='{self.csv_path}'")

        try:
            self.csv_file = self._stack.enter_context(
                open(self.csv_path, mode="r", encoding="utf-8", newline="")
            )
            self.reader = csv.reader(self.csv_file, delimiter=self.delimiter)
        except OSError as err:
            self._ecrire_journal(f"ERREUR ouverture CSV '{self.csv_path}' : {err}")
            self._stack.close()
            raise OSError(f"Impossible de lire le fichier CSV '{self.csv_path}' : {err}") from err

        return self

    def executer_operations(self, fail_on_error: bool = False) -> list[str]:
        """Lit chaque ligne du CSV, exécute un traitement simulé et trace l'avancement."""
        if self.reader is None:
            raise RuntimeError("BatchProcessor doit être utilisé dans un bloc 'with'.")

        resultats: list[str] = []

        for num_ligne, ligne in enumerate(self.reader, start=1):
            if not ligne or all(not col.strip() for col in ligne):
                continue

            operation = " | ".join(col.strip() for col in ligne)
            self._ecrire_journal(f"Ligne {num_ligne} - Début opération : {operation}")

            try:
                if fail_on_error and "ERREUR" in operation.upper():
                    raise ValueError(f"Opération invalide détectée ligne {num_ligne} : {operation}")

                resultat_ligne = f"[OK L{num_ligne}] {operation.upper()}"
                print(resultat_ligne)
                resultats.append(resultat_ligne)
                self._ecrire_journal(f"Ligne {num_ligne} - Fin opération (SUCCES) : {operation}")

            except Exception as err:
                self._ecrire_journal(f"Ligne {num_ligne} - Fin opération (ECHEC) : {err}")
                if fail_on_error:
                    raise

        return resultats

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if exc_type is not None:
            self._ecrire_journal(
                f"FIN traitement batch avec EXCEPTION ({exc_type.__name__}: {exc_val})"
            )
        else:
            self._ecrire_journal(f"FIN traitement batch (NORMAL) | Source CSV='{self.csv_path}'")

        # Ferme systématiquement csv_file et log_file, même en cas d'exception
        self._stack.close()
        self.csv_file = None
        self.log_file = None

        # False : laisse l'exception éventuelle se propager après le nettoyage
        return False


if __name__ == "__main__":
    csv_exemple = "operations_demo.csv"
    with open(csv_exemple, mode="w", encoding="utf-8", newline="") as f:
        f.write("OP-01;Synchronisation inventaire\n")
        f.write("OP-02;Sauvegarde base clients\n")
        f.write("OP-03;ERREUR_SIMULEE\n")
        f.write("OP-04;Purge cache\n")

    # 1. Traitement nominal
    print("--- Exécution normale ---")
    with BatchProcessor(csv_exemple, "journal.log") as batch:
        batch.executer_operations(fail_on_error=False)

    # 2. Traitement interrompu par une exception : les deux fichiers sont quand même fermés
    print("\n--- Exécution avec exception ---")
    try:
        with BatchProcessor(csv_exemple, "journal.log") as batch:
            batch.executer_operations(fail_on_error=True)
    except ValueError as e:
        print(f"Exception attrapée à l'extérieur du bloc with : {e}")

    print("\n--- Contenu de journal.log ---")
    with open("journal.log", mode="r", encoding="utf-8") as jf:
        print(jf.read())