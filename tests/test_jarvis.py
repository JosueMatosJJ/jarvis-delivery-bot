import asyncio
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.update({
    'TELEGRAM_TOKEN': 'token-de-teste',
    'GEMINI_API_KEY': 'chave-de-teste',
    'MEU_ID_TELEGRAM': '123',
})

# Stubs das bibliotecas externas: o teste não usa Telegram nem Gemini reais.
schedule = types.ModuleType('schedule')
schedule.every = lambda: None
sys.modules['schedule'] = schedule

dotenv = types.ModuleType('dotenv')
dotenv.load_dotenv = lambda: None
sys.modules['dotenv'] = dotenv

google = types.ModuleType('google')
genai = types.ModuleType('google.genai')
genai.Client = lambda api_key: object()
google.genai = genai
sys.modules['google'] = google
sys.modules['google.genai'] = genai

telegram = types.ModuleType('telegram')
telegram.Update = object
sys.modules['telegram'] = telegram

telegram_ext = types.ModuleType('telegram.ext')
telegram_ext.ApplicationBuilder = object
telegram_ext.ContextTypes = types.SimpleNamespace(DEFAULT_TYPE=object)
telegram_ext.MessageHandler = object
telegram_ext.filters = types.SimpleNamespace(TEXT=1, COMMAND=2, VOICE=4)
sys.modules['telegram.ext'] = telegram_ext

import jarvis_delivery as jarvis
import manutencao


class FakeMessage:
    def __init__(self):
        self.respostas = []

    async def reply_text(self, texto):
        self.respostas.append(texto)


class FakeUpdate:
    def __init__(self):
        self.message = FakeMessage()
        self.effective_user = types.SimpleNamespace(id=123)


class JarvisTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        manutencao.DB_NAME = str(Path(self.tmp.name) / 'delivery.db')
        jarvis.init_db()

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def executar(self, dados):
        update = FakeUpdate()
        asyncio.run(jarvis.executar_acao(update, None, dados))
        return update.message.respostas

    def registros(self):
        with sqlite3.connect('delivery.db') as conn:
            return conn.execute(
                'SELECT tipo, valor, descricao FROM financeiro ORDER BY rowid'
            ).fetchall()

    def test_ganho_nao_vira_gasto(self):
        respostas = self.executar({
            'intencao': 'FINANCEIRO', 'tipo': 'ganho',
            'valor': '1.234,56', 'descricao': 'serviço',
        })
        self.assertEqual(self.registros(), [('ganho', 1234.56, 'serviço')])
        self.assertIn('GANHO registrado', respostas[0])
        self.assertIn('R$ 1.234,56', respostas[0])

    def test_gasto_valido(self):
        self.executar({
            'intencao': 'FINANCEIRO', 'tipo': 'gasto',
            'valor': 45, 'descricao': 'mercado',
        })
        self.assertEqual(self.registros(), [('gasto', 45.0, 'mercado')])

    def test_financeiro_invalido_nao_grava(self):
        for dados in [
            {'intencao': 'FINANCEIRO', 'tipo': 'outro', 'valor': 10},
            {'intencao': 'FINANCEIRO', 'tipo': 'gasto', 'valor': None},
            {'intencao': 'FINANCEIRO', 'tipo': 'gasto', 'valor': -5},
            {'intencao': 'FINANCEIRO', 'tipo': 'gasto', 'valor': 'abc'},
            {'intencao': 'FINANCEIRO', 'tipo': 'gasto', 'valor': True},
        ]:
            respostas = self.executar(dados)
            self.assertIn('Não registrei', respostas[0])
        self.assertEqual(self.registros(), [])

    def test_dados_invalidos_e_acao_desconhecida_respondem(self):
        for dados in [None, [], {}, {'intencao': 'DESCONHECIDA'}]:
            respostas = self.executar(dados)
            self.assertTrue(respostas)

    def test_km_invalido_e_retrocesso(self):
        respostas = self.executar({'intencao': 'ATUALIZAR_KM', 'km': 'abc'})
        self.assertIn('inválida', respostas[0])

        respostas = self.executar({
            'intencao': 'TROCA_OLEO', 'km': 43000, 'valor': 80,
        })
        self.assertIn('registrada aos 43000km', respostas[0])

        respostas = self.executar({'intencao': 'ATUALIZAR_KM', 'km': 42000})
        self.assertIn('Não atualizei', respostas[0])

        respostas = self.executar({
            'intencao': 'TROCA_OLEO', 'km': 42000, 'valor': 80,
        })
        self.assertIn('Não registrei', respostas[0])

    def test_troca_oleo_valor_invalido(self):
        respostas = self.executar({
            'intencao': 'TROCA_OLEO', 'km': 43000, 'valor': -1,
        })
        self.assertIn('Não registrei', respostas[0])


if __name__ == '__main__':
    unittest.main()
