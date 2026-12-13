# Jarvis — bot pessoal no Telegram

Bot pessoal em Python para controlar gastos, ganhos, metas financeiras e a manutenção da moto por mensagens de texto ou áudio no Telegram.

A mensagem enviada ao bot é interpretada pela IA do Google (Gemini), que devolve a ação em JSON. O programa executa a ação e grava os dados em um banco SQLite local.

## O que ele faz

- Registra gastos e ganhos a partir de frases comuns, sem comandos.
- Cria metas financeiras e acompanha quanto já foi guardado para cada uma.
- Consulta o saldo do mês corrente.
- Aceita mensagens de voz: o áudio é enviado ao Gemini para transcrição e interpretação.
- Registra a quilometragem da troca de óleo da moto e avisa quando a próxima troca está perto.
- Faz uma verificação diária às 8h e avisa se os gastos do dia passarem da meta diária calculada a partir das metas cadastradas.
- Só responde ao usuário autorizado pelo ID do Telegram.

## Exemplos de mensagens

```text
Gastei 45 reais no mercado
Recebi 300 reais de um serviço
Quero guardar 2000 reais para a reserva
Qual é meu saldo deste mês?
Troquei o óleo da moto com 12500 km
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

Depois execute:

```bash
python jarvis_delivery.py
```

O banco `jarvis.db` é criado automaticamente na primeira execução.

## Estrutura

```text
jarvis_delivery.py  # bot, interpretação das mensagens e ações financeiras
manutencao.py       # controle de troca de óleo da moto
requirements.txt    # dependências do projeto
.env.example        # modelo das variáveis de ambiente, sem segredos
```

## Limitações conhecidas

- Projeto pessoal, feito para um único usuário.
- Ainda não tem testes automatizados.
- A interpretação depende da resposta da IA em JSON; mensagens ambíguas podem ser classificadas errado.
