import os
import logging
logger = logging.getLogger()

#TODO: 将FileHandler里的功能加入，包括解压缩，压缩
class DiskManager:
    def get_disk_space(input_profiling_path, profiling_data_size_gb):
        try:
            if not os.path.exists(input_profiling_path):
                raise ValueError(f"路径不存在：{input_profiling_path}")
            
            if not os.access(input_profiling_path, os.R_OK):
                raise PermissionError(f"无读取权限：{input_profiling_path}")

            statvfs = os.statvfs(input_profiling_path)
            disk_free = statvfs.f_frsize * statvfs.f_bavail  # 可用的块大小和可用的块数量
            disk_free_gb = disk_free / (1024 ** 3)  # 转换为 GB

            if disk_free_gb - profiling_data_size_gb > 50:
                expected_free_space_gb = disk_free_gb - profiling_data_size_gb
                return disk_free, expected_free_space_gb
            else:
                raise ValueError(f"磁盘空间不足：{disk_free_gb:.2f} GB, 输入数据大小是 {profiling_data_size_gb} GB")

        except FileNotFoundError:
            raise ValueError(f"输入路径错误：{input_profiling_path}")
        except PermissionError as e:
            logger.error(str(e))
            raise
        except Exception as e:
            logger.error(f"意外错误：{e}")
            raise

    def get_folder_size(folder_path):
        total_size = 0
        for dirpath, filenames in os.walk(folder_path):
            for file in filenames:
                file_path = os.path.join(dirpath, file)
                if os.path.isfile(file_path):
                    total_size += os.path.getsize(file_path)
        return total_size

# 获取当前路径下的磁盘空余空间

if __name__ == "__main__":
    try:
        current_path = os.getcwd()
        input_path = "/dev/tmp_400g_prof_data/"
        result  = DiskManager.get_folder_size(input_path)
        result = result / (1024 ** 3)
        current_free_space, expected_free_space = DiskManager.get_disk_space(os.path.abspath(input_path), result)
        print(f"当前路径下的可用磁盘空间: {current_free_space / (1024 ** 3):.2f} GB")
        print(f"完成后预计剩余磁盘空间: {expected_free_space:.2f} GB")
    except RuntimeError as e:
        print(f"[ERROR] {e}")