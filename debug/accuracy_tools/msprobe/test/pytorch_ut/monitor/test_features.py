import unittest

import torch
from msprobe.pytorch.monitor.features import (
    cal_avg_token_similarity,
    cal_avg_token_similarity_chunk,
    cal_dist_diff,
    cal_entropy,
    cal_histc,
    cal_kl_divergence,
    cal_qkt,
    cal_sr,
    cal_svd_entropy,
    eff_rank,
    get_max,
    get_mean,
    get_min,
    get_nans,
    get_norm,
    get_sign_matches,
    get_zeros,
    lambda_max_subsample,
    layer_norm_jacobian,
    max_eigenvalue,
    mNTK,
    square_sum,
)


class TestMathFunctions(unittest.TestCase):
    def test_square_sum(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = square_sum(tensor)
        self.assertEqual(result, 14.0)

    def test_get_min(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_min(tensor)
        self.assertEqual(result, 1.0)

    def test_get_mean(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_mean(tensor)
        self.assertAlmostEqual(result, 2.0, places=1)

    def test_get_norm(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_norm(tensor)
        self.assertTrue(torch.allclose(result, torch.tensor(3.7417, dtype=torch.float64), atol=1e-4))

    def test_get_max(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_max(tensor)
        self.assertEqual(result, 3.0)

    def test_get_zeros(self):
        tensor = torch.tensor([1e-10, 2e-10, 3e-10])
        result = get_zeros(tensor, eps=1e-10)
        res = torch.allclose(result, torch.tensor(0.), atol=1e-1)
        self.assertTrue(res)

    def test_get_sign_matches(self):
        tensor_x = torch.tensor([1.0, -1.0, 1.0])
        tensor_y = torch.tensor([1.0, 1.0, -1.0])
        result = get_sign_matches(tensor_x, tensor_y)
        res = torch.allclose(result, torch.tensor(0.3333), atol=1e-4)
        self.assertTrue(res)

    def test_eff_rank(self):
        tensor = torch.tensor([[1.0, 2.0, 3.0, 4.0, 5.0], [1.0, 2.0, 3.0, 4.0, 5.0]])
        result = eff_rank(tensor)
        res = torch.allclose(result, torch.tensor(2), atol=1e-1)
        self.assertTrue(res)

    def test_mNTK(self):
        class MockModule(torch.nn.Module):
            def __init__(self):
                super(MockModule, self).__init__()

            def forward(self, x):
                return x + 1

        module = MockModule()
        tensor = torch.tensor([1.0])
        result = mNTK(module, tensor)
        res = torch.allclose(result, torch.tensor([[1.]]), atol=1e-1)
        self.assertTrue(res)

    def test_lambda_max_subsample(self):
        class MockModule(torch.nn.Module):
            def __init__(self):
                super(MockModule, self).__init__()

            def forward(self, x):
                return x

        module = MockModule()
        tensor = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])
        result = lambda_max_subsample(module, tensor)
        res = torch.allclose(result, torch.tensor(1.0), atol=1e-1)
        self.assertTrue(res)

    def test_cal_histc(self):
        tensor = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])
        result = cal_histc(tensor, bins_total=3, min_val=1.0, max_val=5.0)
        self.assertEqual(result.size(), (3,))

    def test_get_nans(self):
        tensor = torch.tensor([1.0, float('nan'), 3.0])
        result = get_nans(tensor)
        self.assertEqual(result, 1)

    def test_max_eigenvalue(self):
        """测试最大特征值计算"""
        # 创建已知特征值的矩阵
        A = torch.diag(torch.tensor([3.0, 2.0, 1.0], device=self.device))
        
        # 测试不同迭代次数
        for iters in [1, 3, 5]:
            eigval = max_eigenvalue(A, num_iterations=iters)
            self.assertAlmostEqual(eigval.item(), 3.0, delta=0.1)
        
        # 测试非方阵
        non_square = torch.randn(5, 3, device=self.device)
        with self.assertRaises(RuntimeError):
            max_eigenvalue(non_square)
            
        # 测试全零矩阵
        zero_matrix = torch.zeros(3, 3, device=self.device)
        eigval = max_eigenvalue(zero_matrix)
        torch.testing.assert_close(eigval, torch.tensor(0.0))

    # ==================== 注意力机制测试 ====================
    
    def test_cal_entropy(self):
        """测试注意力熵计算"""
        # 创建简单的注意力分数
        qk = torch.tensor([[1.0, 2.0, 3.0],
                           [4.0, 5.0, 6.0],
                           [7.0, 8.0, 9.0]], device=self.device)
        
        # 无mask
        entropy, softmax_max = cal_entropy(qk)
        self.assertGreater(entropy, 0)
        self.assertLess(entropy, 10)  # 熵值应在合理范围内
        self.assertGreater(softmax_max, 0.3)
        self.assertLess(softmax_max, 1.0)
        
        # 带mask
        mask = torch.tensor([[1, 0, 0],
                             [1, 1, 0],
                             [1, 1, 1]], dtype=torch.float, device=self.device)
        entropy, _ = cal_entropy(qk, mask)
        self.assertGreater(entropy, 0)
        
        # 测试全零输入
        zero_qk = torch.zeros(3, 3, device=self.device)
        entropy, softmax_max = cal_entropy(zero_qk)
        self.assertTrue(torch.isfinite(entropy))
        self.assertAlmostEqual(softmax_max.item(), 1/3, delta=0.01)

    def test_cal_qkt(self):
        """测试QK^T计算"""
        # 测试s,b,h,d顺序
        qkt = cal_qkt(self.q, self.k, order="s,b,h,d")
        self.assertEqual(qkt.shape, (10, 10))  # [s, s]
        
        # 测试b,s,h,d顺序
        qkt = cal_qkt(self.q_batch, self.q_batch, order="b,s,h,d")
        self.assertEqual(qkt.shape, (10, 10))  # [s, s]
        
        # 测试无效顺序
        with self.assertRaises(NotImplementedError):
            cal_qkt(self.q, self.k, order="invalid_order")

    # ==================== 矩阵分析测试 ====================
    
    def test_cal_sr(self):
        """测试谱半径计算"""
        # 创建已知谱半径的矩阵
        A = torch.diag(torch.tensor([3.0, 2.0, 1.0], device=self.device))
        sr, eig = cal_sr(A)
        
        # 验证Frobenius范数
        fro_norm = torch.norm(A, p='fro')
        torch.testing.assert_close(sr, fro_norm / 3.0)  # 最大特征值为3
        
        # 测试正交矩阵
        ortho = torch.eye(5, device=self.device)
        sr, eig = cal_sr(ortho)
        torch.testing.assert_close(sr, torch.tensor(1.0))  # 谱半径应为1
        torch.testing.assert_close(eig, torch.tensor(1.0))  # 特征值应为1

    def test_cal_svd_entropy(self):
        """测试SVD熵计算"""
        # 创建低秩矩阵
        low_rank = torch.ones(10, 10, device=self.device)  # 秩为1
        entropy = cal_svd_entropy(low_rank, k=5)
        self.assertAlmostEqual(entropy.item(), 0.0, delta=1e-5)  # 所有"质量"集中在一个奇异值上
        
        # 创建满秩矩阵
        full_rank = torch.randn(10, 10, device=self.device)
        entropy = cal_svd_entropy(full_rank, k=5)
        self.assertGreater(entropy, 0)
        self.assertLess(entropy, 10)  # 熵值应在合理范围内
        
        # 测试k值大于矩阵秩
        entropy = cal_svd_entropy(low_rank, k=10)
        self.assertGreater(entropy, 0)  # 应包含零奇异值

    # ==================== 相似度与距离测试 ====================
    
    def test_cal_avg_token_similarity(self):
        """测试平均token相似度计算"""
        # 创建相同token
        same_tokens = torch.ones(5, 10, device=self.device)
        sim = cal_avg_token_similarity(same_tokens)
        torch.testing.assert_close(sim, torch.tensor(1.0))
        
        # 创建正交token
        ortho_tokens = torch.eye(5, 10, device=self.device)
        sim = cal_avg_token_similarity(ortho_tokens)
        self.assertLess(sim.item(), 0.1)  # 正交向量相似度接近0
        
        # 测试大矩阵分块计算
        large_tokens = torch.randn(1000, 128, device=self.device)
        sim_chunk = cal_avg_token_similarity_chunk(large_tokens, chunk_size=256)
        sim_full = cal_avg_token_similarity(large_tokens)
        self.assertAlmostEqual(sim_chunk.item(), sim_full.item(), delta=0.01)

    def test_layer_norm_jacobian(self):
        """测试层归一化Jacobian计算"""
        # 创建简单输入
        input_tensor = torch.randn(1, 10, device=self.device)
        weight = torch.ones(10, device=self.device)
        
        # 计算Jacobian
        std_x, max_eig = layer_norm_jacobian(input_tensor, weight)
        
        # 验证std计算
        expected_std = torch.std(input_tensor)
        torch.testing.assert_close(std_x, expected_std)
        
        # 验证特征值非负
        self.assertGreater(max_eig.item(), 0)
        
        # 测试零输入
        zero_input = torch.zeros(1, 10, device=self.device)
        with self.assertRaises(RuntimeError):  # 除以零
            layer_norm_jacobian(zero_input, weight)

    def test_cal_kl_divergence(self):
        """测试KL散度计算"""
        # 创建相同分布
        p = torch.randn(100, device=self.device)
        q = p.clone()
        kl = cal_kl_divergence(p, q)
        self.assertAlmostEqual(kl.item(), 0.0, delta=1e-5)
        
        # 创建不同分布
        p = torch.tensor([0.5, 0.5], device=self.device)
        q = torch.tensor([0.9, 0.1], device=self.device)
        kl = cal_kl_divergence(p, q)
        self.assertGreater(kl.item(), 0)
        
        # 测试空输入
        with self.assertRaises(RuntimeError):
            cal_kl_divergence(torch.tensor([]), torch.tensor([1.0]))

    def test_cal_dist_diff(self):
        """测试分布差异计算"""
        # 相同分布
        p = torch.randn(100, device=self.device)
        q = p.clone()
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertAlmostEqual(w1.item(), 0.0, delta=1e-5)
        self.assertAlmostEqual(mean_diff.item(), 0.0, delta=1e-5)
        self.assertAlmostEqual(std_diff.item(), 0.0, delta=1e-5)
        
        # 不同分布
        p = torch.tensor([1.0, 2.0, 3.0, 4.0], device=self.device)
        q = torch.tensor([5.0, 6.0, 7.0, 8.0], device=self.device)
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertGreater(w1.item(), 0)
        self.assertGreater(mean_diff.item(), 0)
        self.assertGreater(std_diff.item(), 0)
        
        # 测试不同形状
        p = torch.randn(100, device=self.device)
        q = torch.randn(200, device=self.device)
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertTrue(torch.isfinite(w1))

if __name__ == '__main__':
    unittest.main()
