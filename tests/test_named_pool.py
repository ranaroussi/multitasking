import unittest

import multitasking


class PoolStateTestCase(unittest.TestCase):
    def setUp(self):
        self.saved_config = multitasking.config.copy()
        multitasking.config.update(
            POOLS={}, TASKS=[], KILL_RECEIVED=False, POOL_NAME='Main',
            ENGINE='thread', MAX_THREADS=2, DAEMON=False,
        )

    def tearDown(self):
        for task in multitasking.get_list_of_tasks():
            task.join(3)
            self.assertFalse(task.is_alive())
        multitasking.config.clear()
        multitasking.config.update(self.saved_config)


class NamedPoolTests(PoolStateTestCase):
    def test_named_pool_returns_its_own_engine_and_thread_count(self):
        multitasking.createPool('io', threads=2, engine='thread')
        multitasking.createPool('cpu', threads=4, engine='process')
        self.assertEqual(
            multitasking.getPool('io'),
            {'name': 'io', 'engine': 'thread', 'threads': 2},
        )

    def test_named_process_pool_while_thread_pool_is_active(self):
        multitasking.createPool('cpu', threads=4, engine='process')
        multitasking.createPool('io', threads=2, engine='thread')
        self.assertEqual(
            multitasking.getPool('cpu'),
            {'name': 'cpu', 'engine': 'process', 'threads': 4},
        )

    def test_unknown_named_pool_raises_key_error(self):
        multitasking.createPool('io', threads=2, engine='thread')
        with self.assertRaises(KeyError):
            multitasking.getPool('missing')

    def test_omitted_name_returns_active_pool(self):
        multitasking.createPool('io', threads=2, engine='thread')
        self.assertEqual(
            multitasking.getPool(),
            {'name': 'io', 'engine': 'thread', 'threads': 2},
        )
