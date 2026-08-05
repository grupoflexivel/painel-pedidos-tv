import logging
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from abre_tela_pedidos import (
    fazer_login,
    interagir_csw,
    preencher_datas,
    mantem_e_atualiza,
    monitorar_abas,
    fazer_logout,
    hora_de_encerrar,
    CSW_ROTINA,
    INTERVALO_SESSAO_MIN,
    RECONEXAO_DELAY_S,
)


# Perfil dedicado para o Chrome do modo TV (necessario para o launch_persistent_context)
USER_DATA_DIR = Path(__file__).parent / "chrome_profile_tv"

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "rpa_pedidos.log"

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def executar_ciclo(p) -> bool:
    """Executa um ciclo completo: abre o Chrome, loga, abre a rotina e mantem em
    modo TV ate a rotacao de sessao (INTERVALO_SESSAO_MIN) ou o horario de encerramento.

    Retorna:
        True  -> atingiu o HORARIO_ENCERRAMENTO (encerrar em definitivo).
        False -> rotacao de sessao (o loop externo deve reiniciar o fluxo).
    """
    data_inicial, data_final, _hoje = preencher_datas()
    logger.info("Período definido: %s até %s", data_inicial, data_final)

    context = None
    try:
        logger.debug("Iniciando Chrome em modo kiosk/fullscreen (TV)")

        # launch_persistent_context respeita os flags de janela (--kiosk),
        # o que o launch() comum ignora. Kiosk = tela cheia total, sem barra
        # de tarefas e sem barra de endereco.
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(USER_DATA_DIR),
            channel="chrome",
            headless=False,
            no_viewport=True,
            ignore_https_errors=True,
            args=[
                "--kiosk",
                "--start-fullscreen",
                "--ignore-certificate-errors",
                "--no-first-run",
                "--disable-infobars",
                "--disable-session-crashed-bubble",
            ],
        )

        page = context.pages[0] if context.pages else context.new_page()

        # Registrado antes do login: o ERP ja abre noticias na primeira tela.
        monitorar_abas(context, page)

        logger.info("Realizando login no CSW...")
        fazer_login(page)
        logger.info("Login concluído.")

        logger.info("Interagindo com rotina %s...", CSW_ROTINA)
        interagir_csw(page, CSW_ROTINA, data_inicial, data_final)

        # Modo TV: retorna ao bater a rotacao de sessao OU o horario de encerramento.
        logger.info(
            "Entrando em modo TV (sessão renova a cada %s min)...",
            INTERVALO_SESSAO_MIN,
        )
        encerrar_definitivo = mantem_e_atualiza(
            page, duracao_max_s=INTERVALO_SESSAO_MIN * 60
        )

        # Sempre desconecta do ERP ao fim do ciclo (rotacao ou encerramento).
        logger.info("Encerrando sessão: logout no ERP...")
        fazer_logout(page)

        return encerrar_definitivo

    finally:
        if context is not None:
            logger.debug("Fechando navegador do ciclo.")
            context.close()


def main() -> None:
    logger.info("===== Início da execução =====")

    with sync_playwright() as p:
        while True:
            if hora_de_encerrar():
                logger.info("Horário de encerramento atingido. Finalizando.")
                break

            try:
                if executar_ciclo(p):
                    logger.info("Horário de encerramento atingido. Finalizando.")
                    break

                logger.info("Rotação de sessão: reiniciando o fluxo...")

            except Exception:
                logger.exception(
                    "Ciclo falhou (ERP/internet fora?). Retentando em %ss...",
                    RECONEXAO_DELAY_S,
                )
                time.sleep(RECONEXAO_DELAY_S)

    logger.info("===== Fim da execução =====")


if __name__ == "__main__":
    main()
