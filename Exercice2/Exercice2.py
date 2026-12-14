from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime
from functools import wraps
from pathlib import Path
import threading


class TimestampMixin:
    """Mixin fournissant un horodatage cohérent."""

    def now_str(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


class LoggerMixin(TimestampMixin):
    """Mixin ajoutant une journalisation horodatée en console et/ou fichier."""

    def log(self, message: str, file_handle=None) -> None:
        ligne = f"[{self.now_str()}] {message}"
        print(ligne)
        if file_handle is not None:
            file_handle.write(ligne + "\n")
            file_handle.flush()


def tracer_action(nom_action: str):
    """Décorateur ajoutant un timestamp automatique avant et après une opération."""

    def decorateur(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            debut = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            print(f"[{debut}] Début : {nom_action}")
            try:
                return func(*args, **kwargs)
            finally:
                fin = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                print(f"[{fin}] Fin   : {nom_action}")

        return wrapper

    return decorateur


# --- Partie 1 : Classe ConnectionManager ---
class ConnectionManager(LoggerMixin):
    def __init__(self, service_name: str, log_file=None):
        self.service_name = service_name
        self.log_file = log_file
        self.connected = False

    def __enter__(self):
        self.connected = True
        self.log(f"Connexion à {self.service_name} établie.", self.log_file)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.connected = False
        self.log(f"Déconnexion de {self.service_name}.", self.log_file)
        if exc_type is not None:
            self.log(
                f"Erreur détectée : {exc_type.__name__} - {exc_value}",
                self.log_file,
            )
        # False : ne masque pas l'exception, laisse la pile sortir normalement
        return False

    @tracer_action("Exécution d'opération sur service")
    def executer_tache(self, payload: str) -> str:
        if not self.connected:
            raise ConnectionError(f"Non connecté à {self.service_name}.")
        self.log(f"Traitement '{payload}' sur {self.service_name}.", self.log_file)
        return f"{self.service_name}:{payload}"


# --- Partie 2 : Composition avec ExitStack et fichiers logs ---
def execution_double_ressource(log_path: str = "log.txt") -> None:
    with ExitStack() as stack:
        log = stack.enter_context(open(log_path, "a", encoding="utf-8"))
        conn = stack.enter_context(ConnectionManager("Serveur X", log_file=log))
        conn.log(f"Tâche effectuée sur {conn.service_name}", log)
        conn.executer_tache("sync_donnees")


# --- Partie 3 : Ajout d'une simulation d'erreur ---
def execution_avec_erreur(log_path: str = "log.txt") -> None:
    with ExitStack() as stack:
        log = stack.enter_context(open(log_path, "a", encoding="utf-8"))
        conn = stack.enter_context(ConnectionManager("Base Y", log_file=log))
        conn.log("Démarrage d'un traitement critique...", log)
        raise RuntimeError("Erreur de traitement")


# --- Extension : Simulation avec plusieurs connexions et gestion parallèle ---
def executer_connexion_worker(service_name: str, log_path: str, lock: threading.Lock, echoue: bool = False) -> str:
    with ExitStack() as stack:
        log = stack.enter_context(open(log_path, "a", encoding="utf-8"))
        conn = stack.enter_context(ConnectionManager(service_name, log_file=log))
        with lock:
            conn.log(f"Worker actif sur {service_name}", log)
        if echoue:
            raise TimeoutError(f"Délai dépassé sur {service_name}")
        return conn.executer_tache("ping_ok")


def simulation_parallele(services: list[str], log_path: str = "log.txt") -> None:
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=len(services)) as pool:
        futures = {
            pool.submit(
                executer_connexion_worker,
                nom,
                log_path,
                lock,
                idx == len(services) - 1,  # simule une erreur sur le dernier service
            ): nom
            for idx, nom in enumerate(services)
        }
        for future in futures:
            nom_srv = futures[future]
            try:
                resultat = future.result()
                print(f"Résultat [{nom_srv}] -> {resultat}")
            except Exception as exc:
                print(f"Échec géré [{nom_srv}] -> {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    fichier_log = Path("log.txt")

    print("=== Partie 1 ===")
    with ConnectionManager("API Paiement") as cm:
        cm.executer_tache("verifier_solde")

    print("\n=== Partie 2 ===")
    execution_double_ressource(str(fichier_log))

    print("\n=== Partie 3 (avec erreur) ===")
    try:
        execution_avec_erreur(str(fichier_log))
    except RuntimeError as err:
        print(f"Exception capturée à l'appelant : {err}")

    print("\n=== Extension : Connexions parallèles ===")
    simulation_parallele(["Service-Auth", "Service-Stock", "Service-Billing"], str(fichier_log))

    print(f"\nContenu de {fichier_log} :")
    print(fichier_log.read_text(encoding="utf-8"))