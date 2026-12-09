import os
import sys
import subprocess
import time

from src.utils.env import env

class Ryu():
    VENV_PATH = env["VENV_PATH"]
    APP_QOS_PATH = env["RYU_QOS_PATH"]
    APP_PORT = env["RYU_PORT"]
    APP_LOG_FILE = env["RYU_LOG_FILE"]
    APP_PATH = 'ryu.app.simple_switch_13'
    APP_REST_API = 'ryu.app.ofctl_rest'

    # Preenchidos quando criado o processo
    process = None 
    log = None

    def __init__(self):
        self.bin = self.getBinary(self.VENV_PATH)

    def getBinary(self, venv_path):

        # OPÇÃO A: Pega automaticamente o binário do .venv que está executando este script
        # return = os.path.join(sys.prefix, 'bin', 'ryu-manager')
        
        # OPÇÃO B: Caso você queira forçar um caminho relativo específico para a pasta do .venv
        # precisa dessa opção pois o sistema roda o main em sudo
        return os.path.abspath(os.path.join(venv_path, 'bin', 'ryu-manager'))
    
    def start(self):

        if not os.path.isfile(self.bin):
            raise FileNotFoundError(f"[!] Binário do ryu-manager não encontrado em: {self.bin}")

        print(f"[*] Executando ryu-manager via .venv: {self.bin}")

        cmd = [
            self.bin,
            '--ofp-tcp-listen-port', self.APP_PORT,
            '--verbose',
            self.APP_PATH,
            self.APP_REST_API,
            self.APP_QOS_PATH
        ]

        self.log = open(self.APP_LOG_FILE, "w")

        # Passa as variáveis de ambiente atuais para manter o contexto do .venv
        env = os.environ.copy()
        env["VIRTUAL_ENV"] = sys.prefix
        env["PATH"] = f"{os.path.join(sys.prefix, 'bin')}:{env.get('PATH', '')}"

        self.process = subprocess.Popen(
            cmd,
            stdout=self.log,
            stderr=subprocess.STDOUT,
            text=True,
            env=env # Garante as variáveis de ambiente do .venv no subprocesso
        )

        time.sleep(2)

        if self.process.poll() is not None:
            self.log.close()
            print(self.APP_LOG_FILE)
            raise RuntimeError(f"[!] Falha ao iniciar o ryu-manager. Verifique {self.APP_LOG_FILE}")
        
        print(f"[*] ryu-manager iniciado.")
    
    def end(self):
        # Garante o encerramento do ryu-manager ao final (mesmo se ocorrer erro)
        if self.process:
            print("[*] Encerrando o ryu-manager...")
            self.process.terminate() # Envia SIGTERM
            self.process.wait()      # Aguarda o processo fechar totalmente
        
        if self.log:
            self.log.close()
            
        print("[*] Processo do Ryu finalizado com sucesso.")