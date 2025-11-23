# Sistema de Leilão Online Distribuído

Sistema distribuído cliente-servidor usando Sockets TCP que gerencia um leilão online em tempo real.

## Descrição

Este projeto implementa um sistema de leilão online onde:
- O servidor mantém conexões TCP persistentes com múltiplos clientes
- Clientes podem fazer lances (BID) e consultar o status do leilão (STATUS)
- O servidor notifica todos os clientes quando um novo lance válido é registrado
- Implementa sincronização para garantir atomicidade nas operações

## Tecnologias

- Python 3.x
- Sockets TCP
- Threading para gerenciar múltiplas conexões
- Locks para sincronização

## Estrutura do Projeto

```
project/
├── README.md
├── server.py          # Servidor do leilão
├── client.py          # Cliente do leilão
└── requirements.txt   # Dependências (se houver)
```

## Como Rodar

### 1. Iniciar o Servidor

Abra um terminal e execute:

```bash
cd /Users/esdrasalbino/Documents/university/network-and-distribuition-systems/project
python3 server.py
```

O servidor irá:
- Iniciar na porta 5555 (padrão)
- Aguardar conexões de clientes
- Exibir logs de todas as operações

### 2. Iniciar os Clientes

Abra novos terminais (um para cada cliente) e execute:

```bash
cd /Users/esdrasalbino/Documents/university/network-and-distribuition-systems/project
python3 client.py
```

### 3. Comandos Disponíveis no Cliente

- **BID <valor>**: Fazer um lance
  ```
  BID 100
  BID 150.50
  ```

- **STATUS**: Consultar o estado atual do leilão
  ```
  STATUS
  ```

- **QUIT**: Sair do leilão
  ```
  QUIT
  ```

## Exemplos de Uso

### Cenário 1: Cliente fazendo lances

```
Cliente conectado ao servidor!
Digite 'BID <valor>' para fazer um lance, 'STATUS' para ver o estado, ou 'QUIT' para sair.

> BID 100
Lance de R$ 100.00 registrado com sucesso!

> STATUS
Estado atual do leilão:
Lance atual: R$ 100.00
Licitante: Cliente-abc123
Tempo restante: 15:30
```

### Cenário 2: Notificações automáticas

Quando outro cliente faz um lance maior, todos recebem notificação:

```
[NOTIFICAÇÃO] Novo lance! Cliente-xyz789 ofereceu R$ 150.00
```

### Cenário 3: Lance inválido

```
> BID 50
Erro: O lance deve ser maior que o lance atual (R$ 150.00)
```

## Funcionalidades Implementadas

### Servidor (`server.py`)

1. **Gerenciamento de Conexões**
   - Aceita múltiplas conexões TCP simultâneas
   - Mantém uma lista de clientes conectados
   - Remove clientes desconectados automaticamente

2. **Processamento de Lances**
   - Valida se o lance é maior que o atual
   - Usa locks para garantir atomicidade
   - Registra o lance vencedor de forma sincronizada

3. **Notificações em Tempo Real**
   - Notifica todos os clientes quando há um novo lance
   - Usa threading para comunicação assíncrona

4. **Gerenciamento de Estado**
   - Mantém o lance atual (valor e ID do cliente)
   - Controla o tempo restante do leilão
   - Finaliza o leilão automaticamente quando o tempo expira

### Cliente (`client.py`)

1. **Conexão Persistente**
   - Mantém conexão TCP com o servidor
   - Recebe notificações em tempo real

2. **Interface Interativa**
   - Interface de linha de comando simples
   - Comandos BID e STATUS

3. **Thread de Recepção**
   - Thread separada para receber notificações do servidor
   - Não bloqueia a entrada do usuário

## Mecanismos de Sincronização

O servidor implementa:
- **Threading.Lock**: Para proteger o acesso ao estado do leilão
- **Operações Atômicas**: Validação e registro de lances são atômicos
- **Broadcast Sincronizado**: Notificações são enviadas de forma sincronizada

## Requisitos

- Python 3.6 ou superior
- Bibliotecas padrão do Python (socket, threading, time, json)

## Configuração

### Porta e Host

Para alterar a porta ou host do servidor, edite as constantes em `server.py`:

```python
HOST = '127.0.0.1'  # Localhost
PORT = 5555         # Porta do servidor
```

E correspondentemente em `client.py`:

```python
HOST = '127.0.0.1'
PORT = 5555
```

### Tempo do Leilão

Para alterar a duração do leilão, edite em `server.py`:

```python
AUCTION_DURATION = 300  # 300 segundos (5 minutos)
```

## Tratamento de Erros

O sistema trata:
- Desconexões inesperadas de clientes
- Lances inválidos (menores que o atual)
- Formato incorreto de comandos
- Erros de rede

## Observações

- O servidor deve ser iniciado antes dos clientes
- Múltiplos clientes podem se conectar simultaneamente
- O leilão finaliza automaticamente após o tempo configurado
- Todos os valores monetários são em formato decimal (ex: 100.50)

## Autor

Esdras Albino

## Data de Entrega

25/11/2025
