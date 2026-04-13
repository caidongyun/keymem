#!/usr/bin/env python3
"""
健康守护模块 - 单元测试套件

测试覆盖:
- 大文件处理 (LargeFileHandler)
- 超时保护 (timeout_guard)
- 自动重试 (with_retry)
- 断点续传 (CheckpointManager)
- 服务守护 (ServiceGuard)
- 资源监控 (ResourceMonitor)
- 健康日志 (HealthLogger)
"""

import unittest
import sys
import os
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from io import StringIO

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    LargeFileHandler,
    timeout_guard, TimeoutError,
    with_retry,
    CheckpointManager, process_with_checkpoints,
    ServiceGuard, HealthStatus,
    ResourceMonitor,
    HealthLogger,
    protected_operation,
    get_health_logger
)


# ========== 测试大文件处理 ==========

class TestLargeFileHandler(unittest.TestCase):
    """测试大文件处理器"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.small_file = self.test_dir / 'small.txt'
        self.small_file.write_text('small content', encoding='utf-8')
        
        # 创建中等文件 (1KB)
        self.medium_file = self.test_dir / 'medium.txt'
        self.medium_file.write_text('x' * 1024, encoding='utf-8')
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_init_small_file(self):
        """测试小文件初始化"""
        handler = LargeFileHandler(str(self.small_file))
        self.assertFalse(handler.is_large_file())
        self.assertLess(handler.file_size, 50 * 1024 * 1024)
    
    def test_init_not_exists(self):
        """测试文件不存在"""
        handler = LargeFileHandler('/nonexistent/file.txt')
        self.assertEqual(handler.file_size, 0)
        self.assertFalse(handler.is_large_file())
    
    def test_read_chunks(self):
        """测试分块读取"""
        handler = LargeFileHandler(str(self.medium_file))
        chunks = list(handler.read_chunks())
        
        self.assertGreater(len(chunks), 0)
        content = ''.join(chunks)
        self.assertEqual(len(content), 1024)
    
    def test_read_lines_chunked(self):
        """测试分块读行"""
        # 创建多行文件
        multi_line = self.test_dir / 'multiline.txt'
        multi_line.write_text('line1\nline2\nline3\n', encoding='utf-8')
        
        handler = LargeFileHandler(str(multi_line))
        lines = list(handler.read_lines_chunked())
        
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], 'line1')
    
    def test_get_file_hash(self):
        """测试文件哈希"""
        handler = LargeFileHandler(str(self.small_file))
        hash1 = handler.get_file_hash()
        
        # 再次计算应该相同
        hash2 = handler.get_file_hash()
        self.assertEqual(hash1, hash2)
        self.assertEqual(len(hash1), 32)  # MD5 长度


# ========== 测试超时保护 ==========

class TestTimeoutGuard(unittest.TestCase):
    """测试超时保护"""
    
    def test_timeout_guard_success(self):
        """测试超时保护 - 成功"""
        with timeout_guard("快速操作", timeout_seconds=2):
            time.sleep(0.1)  # 100ms
        
        # 应该正常完成
        self.assertTrue(True)
    
    def test_timeout_guard_exceed(self):
        """测试超时保护 - 超时"""
        with self.assertRaises(TimeoutError):
            with timeout_guard("慢速操作", timeout_seconds=1):
                time.sleep(2)  # 2 秒，超过 1 秒超时
    
    def test_timeout_guard_max_limit(self):
        """测试超时保护 - 最大限制"""
        # 超过最大限制应该被截断
        with timeout_guard("超长操作", timeout_seconds=7200):  # 2 小时
            time.sleep(0.1)
        
        # 应该正常完成 (实际超时被限制为 1 小时)
        self.assertTrue(True)


# ========== 测试自动重试 ==========

class TestWithRetry(unittest.TestCase):
    """测试自动重试"""
    
    def test_with_retry_success(self):
        """测试重试 - 一次成功"""
        call_count = 0
        
        @with_retry(max_retries=3, delay=0.1)
        def success_func():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = success_func()
        self.assertEqual(result, "success")
        self.assertEqual(call_count, 1)  # 只调用 1 次
    
    def test_with_retry_eventually_success(self):
        """测试重试 - 最终成功"""
        call_count = 0
        
        @with_retry(max_retries=3, delay=0.1)
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("临时故障")
            return "success"
        
        result = flaky_func()
        self.assertEqual(result, "success")
        self.assertEqual(call_count, 3)  # 调用 3 次
    
    def test_with_retry_all_fail(self):
        """测试重试 - 全部失败"""
        call_count = 0
        
        @with_retry(max_retries=2, delay=0.1)
        def always_fail():
            nonlocal call_count
            call_count += 1
            raise ValueError("总是失败")
        
        with self.assertRaises(ValueError):
            always_fail()
        
        # 调用 3 次 (1 次初始 + 2 次重试)
        self.assertEqual(call_count, 3)


# ========== 测试断点续传 ==========

class TestCheckpointManager(unittest.TestCase):
    """测试断点续传管理器"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.checkpoint_file = self.test_dir / 'checkpoint.json'
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_init_new_checkpoint(self):
        """测试新建断点"""
        mgr = CheckpointManager(str(self.checkpoint_file))
        self.assertEqual(mgr.state, {'completed': [], 'progress': 0})
    
    def test_init_existing_checkpoint(self):
        """测试加载已有断点"""
        # 创建断点文件
        self.checkpoint_file.write_text(
            '{"completed": ["item1", "item2"], "progress": 50.0}',
            encoding='utf-8'
        )
        
        mgr = CheckpointManager(str(self.checkpoint_file))
        self.assertIn('item1', mgr.state['completed'])
        self.assertEqual(mgr.get_progress(), 50.0)
    
    def test_save_checkpoint(self):
        """测试保存断点"""
        mgr = CheckpointManager(str(self.checkpoint_file))
        mgr.save_checkpoint('item1', 25.0)
        
        self.assertTrue(mgr.is_completed('item1'))
        self.assertEqual(mgr.get_progress(), 25.0)
    
    def test_save_checkpoint_duplicate(self):
        """测试保存重复断点"""
        mgr = CheckpointManager(str(self.checkpoint_file))
        mgr.save_checkpoint('item1', 25.0)
        mgr.save_checkpoint('item2', 30.0)  # 保存不同项
        
        # 进度应该更新
        self.assertTrue(mgr.is_completed('item1'))
        self.assertTrue(mgr.is_completed('item2'))
        self.assertEqual(mgr.get_progress(), 30.0)
    
    def test_clear_checkpoint(self):
        """测试清除断点"""
        mgr = CheckpointManager(str(self.checkpoint_file))
        mgr.save_checkpoint('item1', 25.0)
        mgr.clear_checkpoint()
        
        self.assertFalse(self.checkpoint_file.exists())
    
    def test_is_completed(self):
        """测试完成检查"""
        mgr = CheckpointManager(str(self.checkpoint_file))
        mgr.save_checkpoint('item1', 25.0)
        
        self.assertTrue(mgr.is_completed('item1'))
        self.assertFalse(mgr.is_completed('item2'))


# ========== 测试服务守护 ==========

class TestServiceGuard(unittest.TestCase):
    """测试服务守护"""
    
    def setUp(self):
        """测试前准备"""
        self.guard = ServiceGuard('test-service', check_interval=1)
    
    def tearDown(self):
        """测试后清理"""
        self.guard.stop()
    
    def test_start_stop(self):
        """测试启动停止"""
        self.guard.start(lambda: HealthStatus.HEALTHY)
        self.assertTrue(self.guard.is_running)
        
        time.sleep(0.5)
        
        self.guard.stop()
        self.assertFalse(self.guard.is_running)
    
    def test_get_status(self):
        """测试获取状态"""
        status = self.guard.get_status()
        
        self.assertEqual(status['service'], 'test-service')
        self.assertEqual(status['status'], HealthStatus.HEALTHY)
        self.assertEqual(status['consecutive_failures'], 0)
    
    def test_update_status_healthy(self):
        """测试状态更新 - 健康"""
        self.guard._update_status(HealthStatus.HEALTHY)
        
        self.assertEqual(self.guard.consecutive_failures, 0)
        self.assertEqual(self.guard.last_check_status, HealthStatus.HEALTHY)
    
    def test_update_status_unhealthy(self):
        """测试状态更新 - 不健康"""
        # 连续 3 次失败
        for _ in range(3):
            self.guard._update_status(HealthStatus.UNHEALTHY)
        
        self.assertEqual(self.guard.consecutive_failures, 3)
        # 应该触发自动恢复 (虽然这里只是日志)


# ========== 测试资源监控 ==========

class TestResourceMonitor(unittest.TestCase):
    """测试资源监控"""
    
    def test_get_memory_usage(self):
        """测试内存使用"""
        memory = ResourceMonitor.get_memory_usage()
        
        self.assertIn('rss_mb', memory)
        self.assertIn('vms_mb', memory)
        self.assertIn('percent', memory)
        self.assertIn('exceeded', memory)
    
    def test_get_cpu_usage(self):
        """测试 CPU 使用"""
        cpu = ResourceMonitor.get_cpu_usage()
        
        self.assertIn('percent', cpu)
        self.assertIn('exceeded', cpu)
    
    def test_get_disk_usage(self):
        """测试磁盘使用"""
        disk = ResourceMonitor.get_disk_usage('/')
        
        self.assertIn('total_gb', disk)
        self.assertIn('used_gb', disk)
        self.assertIn('free_gb', disk)
        self.assertIn('percent', disk)
        self.assertIn('exceeded', disk)
    
    def test_check_all_resources(self):
        """测试检查所有资源"""
        status = ResourceMonitor.check_all_resources()
        
        self.assertIn('memory', status)
        self.assertIn('cpu', status)
        self.assertIn('disk', status)
        self.assertIn('healthy', status)
        
        # healthy 应该是布尔值
        self.assertIsInstance(status['healthy'], bool)


# ========== 测试健康日志 ==========

class TestHealthLogger(unittest.TestCase):
    """测试健康日志"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.log_file = self.test_dir / 'health.log'
        self.logger = HealthLogger(str(self.log_file))
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_log_start(self):
        """测试记录开始"""
        self.logger.log_start("测试操作")
        
        events = self.logger.get_recent_events()
        self.assertGreater(len(events), 0)
        self.assertEqual(events[-1]['event_type'], 'START')
    
    def test_log_complete(self):
        """测试记录完成"""
        self.logger.log_complete("测试操作", duration=10.5, items_processed=100)
        
        events = self.logger.get_recent_events()
        event = events[-1]
        
        self.assertEqual(event['event_type'], 'COMPLETE')
        self.assertEqual(event['details']['duration_seconds'], 10.5)
        self.assertEqual(event['details']['items_processed'], 100)
    
    def test_log_error(self):
        """测试记录错误"""
        self.logger.log_error("测试操作", "测试错误")
        
        events = self.logger.get_recent_events()
        event = events[-1]
        
        self.assertEqual(event['event_type'], 'ERROR')
        self.assertEqual(event['details']['error'], "测试错误")
    
    def test_log_checkpoint(self):
        """测试记录断点"""
        self.logger.log_checkpoint("测试操作", progress=50.0)
        
        events = self.logger.get_recent_events()
        event = events[-1]
        
        self.assertEqual(event['event_type'], 'CHECKPOINT')
        self.assertEqual(event['details']['progress'], 50.0)
    
    def test_log_recovery(self):
        """测试记录恢复"""
        self.logger.log_recovery("测试操作", reason="自动重试成功")
        
        events = self.logger.get_recent_events()
        event = events[-1]
        
        self.assertEqual(event['event_type'], 'RECOVERY')
        self.assertEqual(event['details']['reason'], "自动重试成功")
    
    def test_get_recent_events_limit(self):
        """测试获取最近事件限制"""
        # 记录 150 个事件
        for i in range(150):
            self.logger.log_start(f"操作{i}")
        
        events = self.logger.get_recent_events(limit=100)
        self.assertLessEqual(len(events), 100)
    
    def test_get_recent_events_empty(self):
        """测试获取空事件"""
        logger = HealthLogger(str(self.test_dir / 'nonexistent.log'))
        events = logger.get_recent_events()
        
        self.assertEqual(len(events), 0)


# ========== 测试受保护的操作 ==========

class TestProtectedOperation(unittest.TestCase):
    """测试受保护的操作"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = Path(tempfile.mkdtemp())
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_protected_operation_success(self):
        """测试受保护操作 - 成功"""
        with protected_operation("测试操作", timeout=10):
            time.sleep(0.1)
        
        # 应该正常完成
        self.assertTrue(True)
        
        # 检查日志
        logger = get_health_logger()
        events = logger.get_recent_events(limit=10)
        complete_events = [e for e in events if e['event_type'] == 'COMPLETE']
        self.assertGreater(len(complete_events), 0)
    
    def test_protected_operation_timeout(self):
        """测试受保护操作 - 超时"""
        with self.assertRaises(TimeoutError):
            with protected_operation("慢速操作", timeout=1):
                time.sleep(2)
        
        # 检查错误日志
        logger = get_health_logger()
        events = logger.get_recent_events(limit=10)
        error_events = [e for e in events if e['event_type'] == 'ERROR']
        self.assertGreater(len(error_events), 0)


# ========== 测试断点续传处理 ==========

class TestProcessWithCheckpoints(unittest.TestCase):
    """测试带断点续传的处理"""
    
    def setUp(self):
        """测试前准备"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.checkpoint_file = self.test_dir / 'checkpoint.json'
        self.processed_items = []
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_process_all_items(self):
        """测试处理所有项"""
        items = list(range(5))
        
        def process_func(item):
            self.processed_items.append(item)
        
        completed = process_with_checkpoints(
            items=items,
            process_func=process_func,
            checkpoint_file=str(self.checkpoint_file)
        )
        
        self.assertEqual(completed, 5)
        self.assertEqual(len(self.processed_items), 5)
    
    def test_process_with_existing_checkpoint(self):
        """测试带已有断点的处理"""
        # 创建断点 (前 2 项已完成)
        self.checkpoint_file.write_text(
            '{"completed": ["0", "1"], "progress": 40.0}',
            encoding='utf-8'
        )
        
        items = list(range(5))
        
        def process_func(item):
            self.processed_items.append(item)
        
        completed = process_with_checkpoints(
            items=items,
            process_func=process_func,
            checkpoint_file=str(self.checkpoint_file)
        )
        
        # 应该只处理后 3 项
        self.assertEqual(len(self.processed_items), 3)
        self.assertNotIn(0, self.processed_items)
        self.assertNotIn(1, self.processed_items)
    
    def test_process_with_progress_callback(self):
        """测试带进度回调的处理"""
        items = list(range(3))
        progress_values = []
        
        def process_func(item):
            pass
        
        def progress_callback(progress):
            progress_values.append(progress)
        
        process_with_checkpoints(
            items=items,
            process_func=process_func,
            checkpoint_file=str(self.checkpoint_file),
            progress_callback=progress_callback
        )
        
        self.assertGreater(len(progress_values), 0)


# ========== 测试运行器 ==========

def run_tests():
    """运行所有测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestLargeFileHandler))
    suite.addTests(loader.loadTestsFromTestCase(TestTimeoutGuard))
    suite.addTests(loader.loadTestsFromTestCase(TestWithRetry))
    suite.addTests(loader.loadTestsFromTestCase(TestCheckpointManager))
    suite.addTests(loader.loadTestsFromTestCase(TestServiceGuard))
    suite.addTests(loader.loadTestsFromTestCase(TestResourceMonitor))
    suite.addTests(loader.loadTestsFromTestCase(TestHealthLogger))
    suite.addTests(loader.loadTestsFromTestCase(TestProtectedOperation))
    suite.addTests(loader.loadTestsFromTestCase(TestProcessWithCheckpoints))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出报告
    print("\n" + "="*70)
    print("健康守护模块 - 测试报告")
    print("="*70)
    print(f"运行测试：{result.testsRun}")
    print(f"成功：{result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败：{len(result.failures)}")
    print(f"错误：{len(result.errors)}")
    
    if result.testsRun > 0:
        pass_rate = (result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100
        print(f"通过率：{pass_rate:.1f}%")
    
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
