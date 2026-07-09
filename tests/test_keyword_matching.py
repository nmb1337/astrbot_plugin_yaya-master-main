import sys
import types
import unittest


def _install_astrbot_stubs():
    astrbot = types.ModuleType("astrbot")
    api = types.ModuleType("astrbot.api")
    event = types.ModuleType("astrbot.api.event")
    star = types.ModuleType("astrbot.api.star")
    components = types.ModuleType("astrbot.api.message_components")
    message_result = types.ModuleType("astrbot.core.message.message_event_result")
    core = types.ModuleType("astrbot.core")
    message = types.ModuleType("astrbot.core.message")
    utils = types.ModuleType("astrbot.core.utils")
    path_mod = types.ModuleType("astrbot.core.utils.astrbot_path")
    quart = types.ModuleType("quart")

    class _Filter:
        class EventMessageType:
            GROUP_MESSAGE = "group"

        @staticmethod
        def event_message_type(_message_type):
            def decorator(func):
                return func
            return decorator

    class _Star:
        def __init__(self, *_args, **_kwargs):
            pass

    class _Context:
        pass

    class _AstrMessageEvent:
        pass

    class _Plain:
        def __init__(self, text):
            if not isinstance(text, str):
                raise TypeError("text must be str")
            self.text = text

    class _Image:
        @staticmethod
        def fromURL(url):
            return ("url", url)

        @staticmethod
        def fromFileSystem(path):
            return ("file", path)

    class _MessageChain:
        def __init__(self):
            self.chain = []

        def message(self, component):
            self.chain.append(component)
            return self

    def _register(*_args, **_kwargs):
        def decorator(cls):
            return cls
        return decorator

    event.filter = _Filter
    event.AstrMessageEvent = _AstrMessageEvent
    star.Context = _Context
    star.Star = _Star
    star.register = _register
    api.logger = types.SimpleNamespace(error=lambda *_args, **_kwargs: None,
                                       info=lambda *_args, **_kwargs: None)
    components.Plain = _Plain
    components.Image = _Image
    message_result.MessageChain = _MessageChain
    path_mod.get_astrbot_plugin_data_path = lambda: "."
    quart.jsonify = lambda *args, **kwargs: (args, kwargs)
    quart.request = types.SimpleNamespace(get_json=lambda *_args, **_kwargs: None)

    modules = {
        "astrbot": astrbot,
        "astrbot.api": api,
        "astrbot.api.event": event,
        "astrbot.api.star": star,
        "astrbot.api.message_components": components,
        "astrbot.core": core,
        "astrbot.core.message": message,
        "astrbot.core.message.message_event_result": message_result,
        "astrbot.core.utils": utils,
        "astrbot.core.utils.astrbot_path": path_mod,
        "quart": quart,
    }
    sys.modules.update(modules)


_install_astrbot_stubs()

from main import YaYaPlugin, _find_keyword_match, _format_children_reply


NODES = [
    {"id": "root", "parent_id": None, "keyword": "菜单"},
    {"id": "manager", "parent_id": "root", "keyword": "经理"},
    {"id": "vice", "parent_id": "root", "keyword": "副经理"},
    {"id": "finance", "parent_id": "manager", "keyword": "财政"},
    {"id": "sale", "parent_id": "vice", "keyword": "项目售后"},
]

NUMERIC_KEYWORD_NODES = [
    {"id": "root", "parent_id": None, "keyword": "菜单"},
    {"id": "a1", "parent_id": "root", "keyword": "选项1"},
    {"id": "a2", "parent_id": "root", "keyword": "选项2"},
    {"id": "a3", "parent_id": "root", "keyword": "选项3"},
    {"id": "a4", "parent_id": "root", "keyword": "选项4"},
    {"id": "a5", "parent_id": "root", "keyword": "选项5"},
    {"id": "a6", "parent_id": "root", "keyword": "选项6"},
    {"id": "a7", "parent_id": "root", "keyword": "选项7"},
    {"id": "a8", "parent_id": "root", "keyword": "选项8"},
    {"id": "a9", "parent_id": "root", "keyword": "选项9"},
    {"id": "a10", "parent_id": "root", "keyword": "选项10"},
    {"id": "a11", "parent_id": "root", "keyword": "选项11"},
    {"id": "code11", "parent_id": "a2", "keyword": "11"},
]


class KeywordMatchingTest(unittest.TestCase):
    def setUp(self):
        self.plugin = YaYaPlugin.__new__(YaYaPlugin)
        self.plugin.config = {}

    def test_global_search_matches_leaf_without_root_session(self):
        matched = self.plugin._search_global(NODES, None, "财政")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "finance")

    def test_exact_match_wins_before_shorter_contained_keyword(self):
        matched = self.plugin._search_global(NODES, None, "副经理")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "vice")

    def test_longest_contained_keyword_wins_for_sentence_input(self):
        matched = _find_keyword_match(NODES, "我要找项目售后")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "sale")

    def test_session_children_still_support_number_choice(self):
        matched = self.plugin._search_global(
            NODES, {"node_id": "root"}, "2")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "vice")

    def test_global_keyword_wins_over_current_parent_contained_match(self):
        matched = self.plugin._search_global(
            NODES, {"node_id": "root"}, "副经理项目售后")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "sale")

    def test_exact_numeric_keyword_wins_over_current_number_choice(self):
        matched = self.plugin._search_global(
            NUMERIC_KEYWORD_NODES, {"node_id": "root"}, "11")

        self.assertIsNotNone(matched)
        self.assertEqual(matched["id"], "code11")

    def test_reply_text_keeps_single_plain_message_with_adapter_newlines(self):
        class DummyEvent:
            def __init__(self):
                self.stopped = False

            def stop_event(self):
                self.stopped = True

            def chain_result(self, chain):
                return chain

            def plain_result(self, text):
                return text

        event = DummyEvent()
        result = self.plugin._render_reply(
            event,
            {"reply_text": "  line1\r\nline2\nline3\rline4  ",
             "reply_images": ""},
        )

        self.assertTrue(event.stopped)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].text, "  line1\rline2\rline3\rline4  ")

    def test_menu_reply_contains_only_direct_children(self):
        children = [
            {"keyword": "子项A"},
            {"keyword": "子项B"},
        ]

        self.assertEqual(_format_children_reply(children), "1. 子项A\r2. 子项B")


class DirectSendTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.plugin = YaYaPlugin.__new__(YaYaPlugin)
        self.plugin.config = {}

    async def test_send_reply_uses_direct_message_chain(self):
        class DummyEvent:
            def __init__(self):
                self.stopped = False
                self.sent = []

            def stop_event(self):
                self.stopped = True

            async def send(self, message_chain):
                self.sent.append(message_chain)

        event = DummyEvent()
        await self.plugin._send_reply(
            event,
            {"reply_text": "a\nb", "reply_images": ""},
        )

        self.assertTrue(event.stopped)
        self.assertEqual(len(event.sent), 1)
        self.assertEqual(event.sent[0].chain[0].text, "a\rb")

    async def test_send_plain_coerces_non_string_text(self):
        class DummyEvent:
            def __init__(self):
                self.stopped = False
                self.sent = []

            def stop_event(self):
                self.stopped = True

            async def send(self, message_chain):
                self.sent.append(message_chain)

        event = DummyEvent()
        await self.plugin._send_plain(event, 11)

        self.assertTrue(event.stopped)
        self.assertEqual(event.sent[0].chain[0].text, "11")


if __name__ == "__main__":
    unittest.main()
