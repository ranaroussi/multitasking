import threading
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


class WaitForTasksTests(PoolStateTestCase):
    def test_wait_before_creating_any_pool(self):
        self.assertTrue(multitasking.wait_for_tasks())
        self.assertFalse(multitasking.config['KILL_RECEIVED'])

    def test_wait_on_sync_pool_does_not_disable_later_async_tasks(self):
        multitasking.createPool('sync', threads=0, engine='thread')
        self.assertTrue(multitasking.wait_for_tasks())
        multitasking.createPool('async', threads=2, engine='thread')
        completed = threading.Event()

        @multitasking.task
        def worker():
            completed.set()

        task = worker()
        self.assertIsNotNone(task)
        self.assertTrue(completed.wait(3))

    def test_wait_includes_tasks_from_inactive_pool(self):
        multitasking.createPool('async', threads=2, engine='thread')
        started = threading.Event()
        release = threading.Event()
        joined = threading.Event()
        returned = threading.Event()

        @multitasking.task
        def worker():
            started.set()
            release.wait(3)

        task = worker()
        self.assertTrue(started.wait(3))
        # Observe an actual join attempt instead of relying on a sleep race.
        original_join = task.join

        def observed_join(timeout=None):
            joined.set()
            return original_join(timeout)

        task.join = observed_join
        multitasking.createPool('sync', threads=0, engine='thread')

        def wait():
            try:
                multitasking.wait_for_tasks()
            finally:
                returned.set()

        waiter = threading.Thread(target=wait)
        waiter.start()
        try:
            self.assertTrue(joined.wait(1), 'wait_for_tasks never joined the worker')
            self.assertFalse(returned.is_set())
        finally:
            release.set()
            waiter.join(3)
            self.assertFalse(waiter.is_alive())
        self.assertTrue(returned.is_set())
        self.assertFalse(multitasking.config['KILL_RECEIVED'])

    def test_normal_async_wait_reenables_submissions(self):
        multitasking.createPool('async', threads=2, engine='thread')
        seen = []

        @multitasking.task
        def worker(value):
            seen.append(value)

        worker(1)
        self.assertTrue(multitasking.wait_for_tasks())
        worker(2)
        self.assertTrue(multitasking.wait_for_tasks())
        self.assertEqual(seen, [1, 2])
        self.assertFalse(multitasking.config['KILL_RECEIVED'])
