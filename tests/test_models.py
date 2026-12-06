"""Model modes, request options and the Ollama version check. No network: Ollama is mocked."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlparse

import httpx
from rich.console import Console

from envy_terminal import cli, features

REAL_CLIENT = httpx.Client
THINKING_REPLY = (b'{"message":{"role":"assistant","content":"","thinking":"Let me think."},"done":false}\n'
                  b'{"message":{"role":"assistant","content":"","thinking":" Still thinking."},"done":false}\n'
                  b'{"message":{"role":"assistant","content":"Hi there."},"done":true}\n')
PLAIN_REPLY = b'{"message":{"role":"assistant","content":"Hi there."},"done":true}\n'


def mock_ollama(handler):
    """Send every httpx.Client request the CLI makes to handler instead of the network."""
    return patch.object(cli.httpx, 'Client', lambda *a, **k: REAL_CLIENT(*a, transport=httpx.MockTransport(handler), **k))


def use_models(fast, deep):
    """Pin the configured models, whatever ENVY_FAST_MODEL/ENVY_DEEP_MODEL the test run has."""
    stack = contextlib.ExitStack()
    stack.enter_context(patch.object(features, 'FAST_MODEL', fast))
    stack.enter_context(patch.object(features, 'DEEP_MODEL', deep))
    return stack


def default_models():
    return use_models(features.DEFAULT_MODEL, features.DEFAULT_MODEL)


class VersionTests(unittest.TestCase):
    def test_version_compare(self):
        for ok in ('0.40.21', '0.40.22-rc0', '0.41.0', 'v0.40.21', '1.0.0', '0.40.21+build.5'):
            self.assertTrue(features.ollama_version_ok(ok), ok)
        for bad in ('0.40.20', '0.40.17', '0.40.21-rc1', '0.39.99', '0.0.0', '0.40', '', 'garbage', 'None', None, '0.40.x', '1.2.3.4'):
            self.assertFalse(features.ollama_version_ok(bad), bad)
        self.assertEqual(features.parse_version('0.40.21'), (0, 40, 21, 1))
        self.assertEqual(features.parse_version('0.40.22-rc0'), (0, 40, 22, 0))
        self.assertIsNone(features.parse_version('garbage'))
        self.assertEqual(features.MIN_OLLAMA, (0, 40, 21))


class CheckOllamaTests(unittest.TestCase):
    def check(self, handler):
        out, err = io.StringIO(), io.StringIO()
        with mock_ollama(handler), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(['--check-ollama'])
        return code, out.getvalue() + err.getvalue()

    def test_old_server_fails(self):
        code, text = self.check(lambda request: httpx.Response(200, json={'version': '0.40.17'}))
        self.assertEqual(code, 1)
        self.assertIn('Ollama 0.40.17', text)
        self.assertIn('0.40.21 or newer', text)

    def test_new_server_passes(self):
        for version in ('0.40.21', '0.40.22-rc0', '0.41.0'):
            code, text = self.check(lambda request: httpx.Response(200, json={'version': version}))
            self.assertEqual(code, 0, version)
            self.assertIn('OK', text)

    def test_garbage_version_fails(self):
        code, _ = self.check(lambda request: httpx.Response(200, json={'version': 'unknown'}))
        self.assertEqual(code, 1)

    def test_unreachable_server_fails(self):
        def refuse(request):
            raise httpx.ConnectError('connection refused', request=request)
        code, text = self.check(refuse)
        self.assertEqual(code, 2)
        self.assertIn('No Ollama server answered', text)

    def test_checks_the_server_not_the_cli(self):
        seen = []
        def handler(request):
            seen.append(str(request.url))
            return httpx.Response(200, json={'version': '0.40.21'})
        self.check(handler)
        self.assertEqual(seen, [cli.LOCAL_API + '/api/version'])


class ModeTests(unittest.TestCase):
    def run_python(self, code, **env):
        clean = {k: v for k, v in os.environ.items() if k not in ('ENVY_FAST_MODEL', 'ENVY_DEEP_MODEL', 'ENVY_NUM_CTX')}
        return subprocess.run([sys.executable, '-c', code], env=dict(clean, **env), capture_output=True, text=True, timeout=60)

    def test_defaults_and_overrides_from_environment(self):
        code = 'from envy_terminal import features as f, cli; print(f.FAST_MODEL, f.DEEP_MODEL, cli.MODEL, cli.NUM_CTX)'
        self.assertEqual(self.run_python(code).stdout.split(), ['qwen4:35b-a3b', 'qwen4:35b-a3b', 'qwen4:35b-a3b', '65536'])
        overridden = self.run_python(code, ENVY_FAST_MODEL='qwen3:8b', ENVY_DEEP_MODEL='envy-fable', ENVY_NUM_CTX='32768')
        self.assertEqual(overridden.stdout.split(), ['qwen3:8b', 'envy-fable', 'envy-fable', '32768'])
        bad = self.run_python(code, ENVY_NUM_CTX='lots')
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('ENVY_NUM_CTX', bad.stderr)

    def test_mode_labels(self):
        with default_models():
            self.assertEqual(features.mode_label('fast'), 'Fast · Qwen4 35B-A3B · thinking off')
            self.assertEqual(features.mode_label('deep'), 'Deep · Qwen4 35B-A3B · thinking on')
        with use_models('qwen3:8b', 'envy-fable'):
            self.assertEqual(features.mode_label('fast'), 'Fast · qwen3:8b · thinking off')
            self.assertEqual(features.mode_label('deep'), 'Deep · envy-fable · thinking on')
            self.assertEqual(features.mode_model('deep'), 'envy-fable')

    def test_modes_share_num_ctx_and_set_think(self):
        fast, deep = cli.MODE_OPTIONS['fast'], cli.MODE_OPTIONS['deep']
        self.assertEqual(fast['num_ctx'], deep['num_ctx'])
        self.assertEqual(fast['num_ctx'], cli.NUM_CTX)
        self.assertIs(features.THINK['fast'], False)
        self.assertIs(features.THINK['deep'], True)
        # Model-card sampling: non-thinking for fast, thinking for deep.
        self.assertEqual((fast['temperature'], fast['top_p'], fast['presence_penalty']), (0.7, 0.8, 1.5))
        self.assertEqual((deep['temperature'], deep['top_p'], deep['presence_penalty']), (1.0, 0.95, 0))
        self.assertEqual(cli.HISTORY_CHARS, cli.NUM_CTX * 105000 // 65536)

    def test_mode_commands_show_the_model_and_save_the_choice(self):
        class Prompt:
            def prompt(self, q):
                return 'y'
        with tempfile.TemporaryDirectory() as tmp:
            store = features.LocalStore(Path(tmp) / 'data')
            try:
                app = cli.Research(store)
                out = io.StringIO()
                with default_models():
                    features.handle(app, '/deep', Prompt(), Console(file=out, width=200), cli.user_path)
                    self.assertEqual((app.mode, store.preferences['mode']), ('deep', 'deep'))
                    features.handle(app, '/fast', Prompt(), Console(file=out, width=200), cli.user_path)
                    self.assertEqual((app.mode, store.preferences['mode']), ('fast', 'fast'))
                self.assertIn('Mode: Deep · Qwen4 35B-A3B · thinking on.', out.getvalue())
                self.assertIn('Mode: Fast · Qwen4 35B-A3B · thinking off.', out.getvalue())
                self.assertNotIn('Switching models', out.getvalue())
            finally:
                store.db.close()


class ChatRequestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = features.LocalStore(Path(self.tmp.name) / 'data')
        self.app = cli.Research(self.store)
        self.app.online = False
        self.out = io.StringIO()
        for p in (patch.object(cli, 'console', Console(file=self.out, force_terminal=False, width=200)),
                  patch.object(cli, 'NO_THINK', set())):
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def run_chat(self, mode, replies, model=features.DEFAULT_MODEL, version='0.40.21'):
        """Answer successive /api/chat requests with replies [(status, body)]; return the request payloads."""
        sent, queue = [], list(replies)
        def handler(request):
            if request.url.path == '/api/version':
                return httpx.Response(200, json={'version': version})
            sent.append(json.loads(request.content))
            status, body = queue.pop(0)
            return httpx.Response(status, content=body)
        self.app.mode = mode
        with mock_ollama(handler), use_models(model, model):
            self.app.chat('Hello')
        return sent

    def test_fast_mode_turns_thinking_off(self):
        sent = self.run_chat('fast', [(200, PLAIN_REPLY)])
        self.assertEqual(len(sent), 1)
        self.assertIs(sent[0]['think'], False)
        self.assertEqual(sent[0]['model'], 'qwen4:35b-a3b')
        self.assertEqual(sent[0]['options'], cli.MODE_OPTIONS['fast'])
        self.assertIn('Hi there.', self.out.getvalue())
        self.assertNotIn('Thinking…', self.out.getvalue())

    def test_deep_mode_thinks_and_shows_one_marker(self):
        sent = self.run_chat('deep', [(200, THINKING_REPLY)])
        self.assertIs(sent[0]['think'], True)
        self.assertEqual(sent[0]['options'], cli.MODE_OPTIONS['deep'])
        self.assertEqual(sent[0]['options']['num_ctx'], cli.MODE_OPTIONS['fast']['num_ctx'])
        text = self.out.getvalue()
        self.assertEqual(text.count('Thinking…'), 1)
        self.assertNotIn('Let me think', text)  # the reasoning itself is not printed
        self.assertIn('Hi there.', text)
        self.assertEqual(self.app.messages[-1]['thinking'], 'Let me think. Still thinking.')

    def test_model_without_thinking_retries_once_with_think_off(self):
        refused = (400, b'{"error":"\\"gemma3:27b\\" does not support thinking"}')
        sent = self.run_chat('deep', [refused, (200, PLAIN_REPLY)], model='gemma3:27b')
        self.assertEqual([s['think'] for s in sent], [True, False])
        self.assertIn('gemma3:27b', cli.NO_THINK)
        self.assertIn('does not support thinking', self.out.getvalue())
        # Later requests in this session skip thinking for that model straight away.
        self.assertEqual([s['think'] for s in self.run_chat('deep', [(200, PLAIN_REPLY)], model='gemma3:27b')], [False])

    def test_missing_model_message(self):
        missing = (404, b'{"error":"model \'qwen4:35b-a3b\' not found"}')
        with self.assertRaises(RuntimeError) as caught:
            self.run_chat('fast', [missing])
        message = str(caught.exception)
        self.assertIn('ollama pull qwen4:35b-a3b', message)
        self.assertIn('OLLAMA_HOST=' + urlparse(cli.LOCAL_API).netloc, message)
        self.assertIn('Run setup again', message)
        self.assertNotIn('too old', message)

    def test_old_ollama_message(self):
        with self.assertRaises(RuntimeError) as caught:
            self.run_chat('fast', [(404, b'{"error":"model \'qwen4:35b-a3b\' not found"}')], version='0.40.17')
        self.assertIn('too old', str(caught.exception))
        self.assertIn('0.40.21 or newer', str(caught.exception))
        with self.assertRaises(RuntimeError) as caught:
            self.run_chat('fast', [(500, b'{"error":"unknown model architecture"}')], version='0.40.17')
        self.assertIn('too old', str(caught.exception))
        self.assertIn('unknown model architecture', str(caught.exception))

    def test_warm_up_uses_the_mode_options(self):
        sent = []
        def handler(request):
            sent.append(json.loads(request.content))
            return httpx.Response(200, json={'done': True})
        with mock_ollama(handler):
            cli.warm_model('qwen4:35b-a3b', 'fast')
            cli.warm_model('qwen4:35b-a3b', 'deep')
        self.assertEqual([s['options'] for s in sent], [cli.MODE_OPTIONS['fast'], cli.MODE_OPTIONS['deep']])
        self.assertEqual({s['options']['num_ctx'] for s in sent}, {cli.NUM_CTX})


class StartupWarningTests(unittest.TestCase):
    def test_old_ollama_warns_but_starts(self):
        class OnePrompt:
            def __init__(self, *a, **k):
                pass
            def prompt(self, message=''):
                return '/quit'
        with tempfile.TemporaryDirectory() as tmp:
            store = features.LocalStore(Path(tmp) / 'data')
            orig = cli.Research
            out = io.StringIO()
            try:
                with patch.object(cli, 'PromptSession', OnePrompt), \
                     patch.object(cli, 'warm_model', lambda *a, **k: None), \
                     patch.object(cli, 'ollama_version', lambda timeout=3: '0.40.17'), \
                     patch.object(cli, 'Research', side_effect=lambda s=None: orig(s or store)), \
                     default_models(), contextlib.redirect_stdout(out):
                    cli.main([])
            finally:
                store.db.close()
        self.assertIn('Mode: Fast · Qwen4 35B-A3B · thinking off', out.getvalue())
        self.assertIn('Warning: Ollama 0.40.17', out.getvalue())
        self.assertIn('Session ended', out.getvalue())


if __name__ == '__main__':
    unittest.main()
