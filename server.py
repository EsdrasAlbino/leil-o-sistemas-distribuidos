#!/usr/bin/env python3
"""
Servidor de Leilão Online Distribuído
Sistema de leilão em tempo real usando Sockets TCP
"""

import socket
import threading
import time
import json
from datetime import datetime, timedelta

# Configurações do servidor
HOST = '127.0.0.1'  # Localhost
PORT = 5555         # Porta do servidor
AUCTION_DURATION = 300  # Duração do leilão em segundos (5 minutos)


class AuctionServer:
    def __init__(self, host, port, duration):
        self.host = host
        self.port = port
        self.duration = duration

        # Estado do leilão
        self.current_bid = 0.0
        self.current_bidder_id = None
        self.start_time = time.time()
        self.end_time = self.start_time + duration
        self.auction_active = True

        # Gerenciamento de clientes
        self.clients = {}  # {client_id: socket}
        self.client_lock = threading.Lock()

        # Lock para sincronização de lances
        self.bid_lock = threading.Lock()

        # Socket do servidor
        self.server_socket = None

    def get_time_remaining(self):
        """Retorna o tempo restante do leilão em formato MM:SS"""
        if not self.auction_active:
            return "00:00"

        remaining = max(0, self.end_time - time.time())
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        return f"{minutes:02d}:{seconds:02d}"

    def start(self):
        """Inicia o servidor"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(
            socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            print(f"[SERVIDOR] Iniciado em {self.host}:{self.port}")
            print(f"[SERVIDOR] Duração do leilão: {self.duration} segundos")
            print(f"[SERVIDOR] Aguardando conexões...\n")

            # Thread para monitorar o tempo do leilão
            timer_thread = threading.Thread(
                target=self.auction_timer, daemon=True)
            timer_thread.start()

            # Loop principal para aceitar conexões
            while self.auction_active:
                try:
                    self.server_socket.settimeout(1.0)
                    client_socket, address = self.server_socket.accept()

                    # Gera ID único para o cliente
                    client_id = f"Cliente-{id(client_socket)}"

                    with self.client_lock:
                        self.clients[client_id] = client_socket

                    print(f"[CONEXÃO] {client_id} conectado de {address}")

                    # Envia mensagem de boas-vindas
                    welcome_msg = {
                        'type': 'WELCOME',
                        'client_id': client_id,
                        'message': f'Bem-vindo ao leilão! Seu ID: {client_id}'
                    }
                    self.send_message(client_socket, welcome_msg)

                    # Envia status inicial
                    status_msg = self.get_status_message()
                    self.send_message(client_socket, status_msg)

                    # Cria thread para gerenciar este cliente
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_id),
                        daemon=True
                    )
                    client_thread.start()

                except socket.timeout:
                    continue
                except Exception as e:
                    if self.auction_active:
                        print(f"[ERRO] Ao aceitar conexão: {e}")

        except Exception as e:
            print(f"[ERRO] Ao iniciar servidor: {e}")
        finally:
            self.shutdown()

    def auction_timer(self):
        """Monitora o tempo do leilão e finaliza quando acabar"""
        while self.auction_active:
            remaining = self.end_time - time.time()

            if remaining <= 0:
                print("\n[LEILÃO] Tempo esgotado! Finalizando leilão...")
                self.finalize_auction()
                break

            # Avisos de tempo
            if 55 <= remaining <= 60:
                self.broadcast_notification("Atenção: 1 minuto restante!")
            elif 25 <= remaining <= 30:
                self.broadcast_notification("Atenção: 30 segundos restantes!")
            elif 5 <= remaining <= 10:
                self.broadcast_notification("Atenção: 10 segundos restantes!")

            time.sleep(1)

    def finalize_auction(self):
        """Finaliza o leilão e anuncia o vencedor"""
        self.auction_active = False

        if self.current_bidder_id:
            winner_msg = {
                'type': 'AUCTION_END',
                'message': f'Leilão finalizado! Vencedor: {self.current_bidder_id} com lance de R$ {self.current_bid:.2f}'
            }
        else:
            winner_msg = {
                'type': 'AUCTION_END',
                'message': 'Leilão finalizado! Nenhum lance foi feito.'
            }

        print(f"[LEILÃO] {winner_msg['message']}")
        self.broadcast_message(winner_msg)

        # Fecha todas as conexões
        time.sleep(2)
        self.shutdown()

    def handle_client(self, client_socket, client_id):
        """Gerencia a comunicação com um cliente"""
        try:
            while self.auction_active:
                data = client_socket.recv(1024).decode('utf-8')

                if not data:
                    break

                # Processa comando do cliente
                command = data.strip().upper()
                print(f"[COMANDO] {client_id}: {command}")

                if command == 'QUIT':
                    break
                elif command == 'STATUS':
                    self.handle_status_request(client_socket)
                elif command.startswith('BID '):
                    self.handle_bid(client_socket, client_id, command)
                else:
                    error_msg = {
                        'type': 'ERROR',
                        'message': 'Comando inválido. Use: BID <valor>, STATUS ou QUIT'
                    }
                    self.send_message(client_socket, error_msg)

        except Exception as e:
            print(f"[ERRO] Cliente {client_id}: {e}")
        finally:
            self.remove_client(client_id, client_socket)

    def handle_bid(self, client_socket, client_id, command):
        """Processa um lance do cliente"""
        try:
            # Extrai o valor do lance
            parts = command.split()
            if len(parts) != 2:
                raise ValueError("Formato inválido")

            bid_value = float(parts[1])

            if bid_value <= 0:
                raise ValueError("O lance deve ser positivo")

            # Usa lock para garantir atomicidade
            with self.bid_lock:
                if bid_value <= self.current_bid:
                    error_msg = {
                        'type': 'BID_ERROR',
                        'message': f'Lance deve ser maior que o atual (R$ {self.current_bid:.2f})'
                    }
                    self.send_message(client_socket, error_msg)
                    return

                # Registra o novo lance
                old_bid = self.current_bid
                old_bidder = self.current_bidder_id

                self.current_bid = bid_value
                self.current_bidder_id = client_id

                print(
                    f"[LANCE] {client_id} ofereceu R$ {bid_value:.2f} (anterior: R$ {old_bid:.2f})")

            # Confirma o lance para o cliente
            success_msg = {
                'type': 'BID_SUCCESS',
                'message': f'Lance de R$ {bid_value:.2f} registrado com sucesso!',
                'bid': bid_value
            }
            self.send_message(client_socket, success_msg)

            # Notifica todos os outros clientes sobre o novo lance
            notification = {
                'type': 'NEW_BID',
                'message': f'Novo lance! {client_id} ofereceu R$ {bid_value:.2f}',
                'bid': bid_value,
                'bidder': client_id
            }
            self.broadcast_message(notification, exclude=client_id)

        except ValueError as e:
            error_msg = {
                'type': 'BID_ERROR',
                'message': f'Lance inválido: {str(e)}'
            }
            self.send_message(client_socket, error_msg)

    def handle_status_request(self, client_socket):
        """Retorna o status atual do leilão"""
        status_msg = self.get_status_message()
        self.send_message(client_socket, status_msg)

    def get_status_message(self):
        """Cria mensagem com o status atual do leilão"""
        with self.bid_lock:
            if self.current_bidder_id:
                message = (
                    f"Estado atual do leilão:\n"
                    f"Lance atual: R$ {self.current_bid:.2f}\n"
                    f"Licitante: {self.current_bidder_id}\n"
                    f"Tempo restante: {self.get_time_remaining()}"
                )
            else:
                message = (
                    f"Estado atual do leilão:\n"
                    f"Nenhum lance feito ainda\n"
                    f"Tempo restante: {self.get_time_remaining()}"
                )

        return {
            'type': 'STATUS',
            'message': message,
            'current_bid': self.current_bid,
            'current_bidder': self.current_bidder_id,
            'time_remaining': self.get_time_remaining()
        }

    def send_message(self, client_socket, message):
        """Envia uma mensagem JSON para um cliente"""
        try:
            json_msg = json.dumps(message) + '\n'
            client_socket.sendall(json_msg.encode('utf-8'))
        except Exception as e:
            print(f"[ERRO] Ao enviar mensagem: {e}")

    def broadcast_message(self, message, exclude=None):
        """Envia uma mensagem para todos os clientes conectados"""
        with self.client_lock:
            disconnected = []

            for client_id, client_socket in self.clients.items():
                if client_id == exclude:
                    continue

                try:
                    self.send_message(client_socket, message)
                except Exception as e:
                    print(f"[ERRO] Ao enviar broadcast para {client_id}: {e}")
                    disconnected.append(client_id)

            # Remove clientes desconectados
            for client_id in disconnected:
                if client_id in self.clients:
                    del self.clients[client_id]

    def broadcast_notification(self, text):
        """Envia uma notificação de texto para todos os clientes"""
        notification = {
            'type': 'NOTIFICATION',
            'message': text
        }
        self.broadcast_message(notification)

    def remove_client(self, client_id, client_socket):
        """Remove um cliente da lista e fecha a conexão"""
        print(f"[DESCONEXÃO] {client_id}")

        with self.client_lock:
            if client_id in self.clients:
                del self.clients[client_id]

        try:
            client_socket.close()
        except:
            pass

    def shutdown(self):
        """Encerra o servidor e fecha todas as conexões"""
        print("\n[SERVIDOR] Encerrando...")

        self.auction_active = False

        # Fecha todas as conexões de clientes
        with self.client_lock:
            for client_id, client_socket in list(self.clients.items()):
                try:
                    client_socket.close()
                except:
                    pass
            self.clients.clear()

        # Fecha o socket do servidor
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass

        print("[SERVIDOR] Encerrado")


def main():
    """Função principal"""
    print("=" * 60)
    print("SERVIDOR DE LEILÃO ONLINE DISTRIBUÍDO")
    print("=" * 60)
    print()

    server = AuctionServer(HOST, PORT, AUCTION_DURATION)

    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVIDOR] Interrompido pelo usuário")
        server.shutdown()


if __name__ == "__main__":
    main()
