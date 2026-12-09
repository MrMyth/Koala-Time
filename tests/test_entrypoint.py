"""Проверка, что main.py вызывает приложение при прямом запуске и в EXE."""
import ast
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class EntrypointTests(unittest.TestCase):
    def test_main_module_invokes_main(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "main.py"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="main.py")

        guarded_calls = []
        for node in tree.body:
            if not isinstance(node, ast.If):
                continue
            test = node.test
            if (isinstance(test, ast.Compare)
                    and isinstance(test.left, ast.Name) and test.left.id == "__name__"
                    and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
                    and len(test.comparators) == 1
                    and isinstance(test.comparators[0], ast.Constant)
                    and test.comparators[0].value == "__main__"):
                guarded_calls.extend(
                    item for item in ast.walk(node)
                    if isinstance(item, ast.Call)
                    and isinstance(item.func, ast.Name) and item.func.id == "main"
                )

        self.assertTrue(guarded_calls, "main.py не вызывает main() под __name__ == '__main__'")

    def test_engine_starts_after_tray_is_attached(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "main.py"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="main.py")
        starts = [node for node in ast.walk(tree)
                  if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute)
                  and node.func.attr == "start"
                  and isinstance(node.func.value, ast.Name)
                  and node.func.value.id == "engine"]
        tray_calls = [node for node in ast.walk(tree)
                      if isinstance(node, ast.Call)
                      and isinstance(node.func, ast.Attribute)
                      and node.func.attr == "set_tray"
                      and isinstance(node.func.value, ast.Name)
                      and node.func.value.id == "win"]
        self.assertEqual(len(starts), 1)
        self.assertEqual(len(tray_calls), 1)
        self.assertGreater(starts[0].lineno, tray_calls[0].lineno)

    def test_shutdown_does_not_retry_unconditional_alarm_save(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "main.py"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="main.py")
        quit_handlers = [node for node in ast.walk(tree)
                         if isinstance(node, ast.FunctionDef) and node.name == "_on_quit"]
        self.assertEqual(len(quit_handlers), 1)
        unconditional_saves = [node for node in ast.walk(quit_handlers[0])
                               if isinstance(node, ast.Call)
                               and isinstance(node.func, ast.Attribute)
                               and node.func.attr == "save"
                               and isinstance(node.func.value, ast.Name)
                               and node.func.value.id == "alarms"]
        self.assertEqual(unconditional_saves, [])

    def test_instance_listener_starts_before_data_loading(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "main.py"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="main.py")
        listeners = [node for node in ast.walk(tree)
                     if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute)
                     and node.func.attr == "start_listening"]
        configs = [node for node in ast.walk(tree)
                   if isinstance(node, ast.Call)
                   and isinstance(node.func, ast.Name)
                   and node.func.id == "ConfigStore"]
        self.assertEqual(len(listeners), 1)
        self.assertEqual(len(configs), 1)
        self.assertLess(listeners[0].lineno, configs[0].lineno)

    def test_qt_shutdown_follows_instance_release(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "main.py"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="main.py")
        matching_finally = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Try):
                continue
            releases = [item for item in node.finalbody
                        if isinstance(item, ast.Expr)
                        and isinstance(item.value, ast.Call)
                        and isinstance(item.value.func, ast.Attribute)
                        and item.value.func.attr == "release"
                        and isinstance(item.value.func.value, ast.Name)
                        and item.value.func.value.id == "single"]
            shutdowns = [item for item in node.finalbody
                         if isinstance(item, ast.Expr)
                         and isinstance(item.value, ast.Call)
                         and isinstance(item.value.func, ast.Attribute)
                         and item.value.func.attr == "shutdown"
                         and isinstance(item.value.func.value, ast.Name)
                         and item.value.func.value.id == "app"]
            if releases and shutdowns:
                matching_finally.append((releases[0], shutdowns[0]))
        self.assertEqual(len(matching_finally), 1)
        self.assertLess(matching_finally[0][0].lineno, matching_finally[0][1].lineno)

    def test_exe_output_name_matches_product_name(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "KoalaTime.spec"), "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename="KoalaTime.spec")
        output_names = [keyword.value.value
                        for node in ast.walk(tree)
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == "EXE"
                        for keyword in node.keywords if keyword.arg == "name"]
        self.assertEqual(output_names, ["Koala Time"])

        with open(os.path.join(root, "build_exe.bat"), "rb") as f:
            raw = f.read()
        text = raw.decode("cp866")
        self.assertIn('if not exist "dist\\Koala Time.exe"', text)
        self.assertIn('call koala_message.bat', text)
        self.assertIn('Done: dist\\Koala Time.exe', text)
        self.assertNotIn("KoalaTime.exe", text)
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))

        with open(os.path.join(root, "README.md"), "r", encoding="utf-8") as f:
            self.assertIn("dist/Koala Time.exe", f.read())

    def test_setup_batch_repairs_unusable_venv(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "setup.bat"), "rb") as f:
            raw = f.read()
        text = raw.decode("cp866")
        normalized = text.replace(chr(92), "/")
        health_check = (
            'if exist "venv/Scripts/python.exe" if exist "venv/Scripts/pythonw.exe" (\r\n'
            '    "venv/Scripts/python.exe" -c "import sys, pip; '
            'sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul\r\n'
            '    if not errorlevel 1 set "VENV_OK=1"\r\n'
            ')\r\n'
        )
        self.assertIn(health_check, normalized)
        self.assertIn('rmdir /s /q "venv"', text)
        self.assertNotIn("/dev/null", text)
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))

    def test_readme_matches_launcher_and_portable_setup(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "README.md"), "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("pythonw.exe", text)
        self.assertIn("без `venv`", text)


if __name__ == "__main__":
    unittest.main()
