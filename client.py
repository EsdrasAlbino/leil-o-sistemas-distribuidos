#!/usr/bin/env python3
"""
Cliente de Leilão Online Distribuído
Cliente para participar do leilão em tempo real
"""

import socket
import threading
import json
import sys

# Configurações do cliente
HOST = '127.0.0.1'
PORT = 5555


class AuctionClient:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.client_id = None

    def connect(self):
        """Conecta ao servidor"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            print(f"Cliente conectado ao servidor {self.host}:{self.port}!")
            return True
        except Exception as e:
            print(f"[ERRO] Não foi possível conectar ao servidor: {e}")
            return False

    def receive_messages(self):
        """Thread para receber mensagens do servidor"""
        buffer = ""

        while self.connected:
            try:
                data = self.socket.recv(4096).decode('utf-8')

                if not data:
                    print("\n[DESCONECTADO] Servidor encerrou a conexão.")
                    self.connected = False
                    break

                buffer += data

                # Processa mensagens JSON completas
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        try:
                            message = json.loads(line)
                            self.handle_message(message)
                        except json.JSONDecodeError:
                            print(f"[ERRO] Mensagem inválida recebida: {line}")

            except Exception as e:
                if self.connected:
                    print(f"\n[ERRO] Ao receber mensagem: {e}")
                    self.connected = False
                break

    def handle_message(self, message):
        """Processa mensagens recebidas do servidor"""
        msg_type = message.get('type', '')
        msg_text = message.get('message', '')

        if msg_type == 'WELCOME':
            self.client_id = message.get('client_id', 'Unknown')
            print(f"\n{msg_text}")

        elif msg_type == 'STATUS':
            print(f"\n{msg_text}")

        elif msg_type == 'BID_SUCCESS':
            print(f"\n✓ {msg_text}")

        elif msg_type == 'BID_ERROR':
            print(f"\n✗ Erro: {msg_text}")

        elif msg_type == 'NEW_BID':
            print(f"\n[NOTIFICAÇÃO] {msg_text}")

        elif msg_type == 'NOTIFICATION':
            print(f"\n[AVISO] {msg_text}")

        elif msg_type == 'AUCTION_END':
            print(f"\n{'='*60}")
            print(msg_text)
            print('='*60)
            self.connected = False

        elif msg_type == 'ERROR':
            print(f"\n✗ {msg_text}")

        # Reexibe o prompt
        if self.connected:
            print("\n> ", end='', flush=True)

    def send_command(self, command):
        """Envia um comando para o servidor"""
        try:
            self.socket.sendall((command + '\n').encode('utf-8'))
        except Exception as e:
            print(f"[ERRO] Ao enviar comando: {e}")
            self.connected = False

    def start(self):
        """Inicia o cliente"""
        if not self.connect():
            return

        # Thread para receber mensagens
        receive_thread = threading.Thread(
            target=self.receive_messages, daemon=True)
        receive_thread.start()

        # Aguarda um pouco para receber mensagens iniciais
        import time
        time.sleep(0.5)

        print("\nDigite 'BID <valor>' para fazer um lance, 'STATUS' para ver o estado, ou 'QUIT' para sair.")
        print("\nExemplos:")
        print("  BID 100")
        print("  BID 150.50")
        print("  STATUS")
        print()

        # Loop principal de input
        try:
            while self.connected:
                try:
                    command = input("> ").strip()

                    if not command:
                        continue

                    if command.upper() == 'QUIT':
                        print("Saindo do leilão...")
                        self.send_command('QUIT')
                        break

                    elif command.upper() == 'HELP':
                        self.show_help()

                    elif command.upper() == 'STATUS':
                        self.send_command('STATUS')

                    elif command.upper().startswith('BID '):
                        # Valida formato básico antes de enviar
                        try:
                            parts = command.split()
                            if len(parts) == 2:
                                value = float(parts[1])
                                if value > 0:
                                    self.send_command(command)
                                else:
                                    print(
                                        "✗ Erro: O valor do lance deve ser positivo")
                            else:
                                print("✗ Erro: Formato inválido. Use: BID <valor>")
                        except ValueError:
                            print(
                                "✗ Erro: Valor inválido. Use números (ex: BID 100 ou BID 150.50)")

                    else:
                        print(
                            "✗ Comando não reconhecido. Digite 'HELP' para ver os comandos disponíveis.")

                except EOFError:
                    break
                except KeyboardInterrupt:
                    print("\nInterrompido pelo usuário")
                    break

        finally:
            self.disconnect()

    def show_help(self):
        """Exibe ajuda com os comandos disponíveis"""
        print("\nComandos disponíveis:")
        print("  BID <valor>  - Fazer um lance (ex: BID 100 ou BID 150.50)")
        print("  STATUS       - Ver o estado atual do leilão")
        print("  HELP         - Exibir esta ajuda")
        print("  QUIT         - Sair do leilão")
        print()

    def disconnect(self):
        """Desconecta do servidor"""
        self.connected = False

        if self.socket:
            try:
                self.socket.close()
            except:
                pass

        print("\nDesconectado do servidor.")


def main():
    """Função principal"""
    print("=" * 60)
    print("CLIENTE DE LEILÃO ONLINE")
    print("=" * 60)
    print()

    client = AuctionClient(HOST, PORT)

    try:
        client.start()
    except KeyboardInterrupt:
        print("\n\nInterrompido pelo usuário")
        client.disconnect()


if __name__ == "__main__":
    main()
