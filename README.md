# Jarvis — bot pessoal no Telegram

Bot pessoal em Python para registrar movimentações financeiras e acompanhar a troca de óleo da moto por mensagens de texto ou áudio no Telegram.

A mensagem é interpretada pela IA do Google (Gemini), que devolve a ação em JSON. O programa executa a ação e grava os dados em um banco SQLite local chamado `delivery.db`.

## O que ele faz hoje

- Registra movimentações financeiras a partir de frases comuns, sem comandos.
- Aceita mensagens de voz: o áudio é enviado ao Gemini para transcrição e interpretação.
- Registra a quilometragem da troca de óleo da moto.
- Consulta quantos quilômetros faltam para a próxima troca de óleo.
- Envia uma mensagem diária às 8h perguntando a quilometragem atual da moto, se o computador estiver ligado.
- Só responde ao usuário autorizado pelo ID do Telegram, em texto e em áudio.

## Exemplos de mensagens

```text
Gastei 45 reais no mercado
Troquei o óleo da moto com 12500 km
Quantos quilômetros faltam para a próxima troca de óleo?
```

## Tecnologias

- Python
- python-telegram-bot
- Google Gemini (`google-genai`)
- SQLite
- python-dotenv
- schedule

## Como rodar

Pré-requisitos: Python 3.10 ou mais recente, um bot criado no BotFather e uma chave de API do Gemini.

```bash
git clone https://github.com/JosueMatosJJ/jarvis-delivery-bot.git
cd jarvis-delivery-bot
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Preencha o arquivo `.env`:

```env
TELEGRAM_TOKEN=token_do_bot
GEMINI_API_KEY=chave_do_gemini
MEU_ID_TELEGRAM=seu_id_numerico_no_telegram
```

Depois execute, a partir da pasta do projeto:

```bash
python jarvis_delivery.py
```

O banco `delivery.db` é criado automaticamente na primeira execução.

## Estrutura

```text
jarvis_delivery.py  # bot, interpretação das mensagens e registro financeiro
manutencao.py       # controle de troca de óleo da moto
requirements.txt    # dependências do projeto
.env.example        # modelo das variáveis de ambiente, sem segredos
```

Os demais arquivos Python da raiz são scripts experimentais usados para descobrir modelos disponíveis do Gemini e não fazem parte do bot.

## Limitações conhecidas

- Projeto pessoal, feito para um único usuário.
- Ainda não tem testes automatizados, consulta de saldo, metas financeiras nem comando para corrigir ou desfazer lançamentos.
- A interpretação depende da resposta da IA em JSON; mensagens ambíguas podem ser classificadas errado.
- O lembrete das 8h só é enviado se o computador estiver ligado nesse horário.
