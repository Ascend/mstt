import os
import tarfile
import zipfile
import glob

from profiler.precheck.runner.config import DistributeInfo


def call_analyzer(input_profiling_path, output_path):
    # local iSmport，可以只在master上安装advisor依赖
    from profiler.precheck.taskmanager.taskmanager import TaskManager
    all_analyzer = TaskManager.all_analyzer
    for analyzer in all_analyzer:
        TaskManager.get_result(analyzer=analyzer, input_profiling_path=input_profiling_path, output_path=output_path)


class AdvisorRunner:
    def __init__(self, src_dir, des_dir, config: DistributeInfo, *args, **kwargs):
        self.src_dir = src_dir
        self.dest_dir = des_dir
        self.config = config

        print('{} init, args: {}, kwargs: {}'.format(self.__class__.__name__, args, kwargs))

        self.archive_extract_dir = os.path.join(self.dest_dir, 'prof_unzipped')
        os.makedirs(self.archive_extract_dir, exist_ok=True)

    def run(self):
        # Step 1: Use os.walk to find all zip and tar files in the source directory
        for root, dirs, files in os.walk(self.src_dir):
            for file in files:
                # Step 2: Check if the file has .zip or .tar extension
                if any(file.endswith(ext) for ext in ['.zip', '.tar', '.tar.gz', '.tgz', ]):
                    self.extract(os.path.join(root, file), self.archive_extract_dir)

        # Step 3: Find and print all .txt files
        if self.config.node_rank == 0 and self.config.local_rank == 0:
            self.find_txt_files(self.archive_extract_dir)

    def extract(self, archive_file, extract_dir):
        """Unzip or untar the specified archive file."""

        # Check if the file is a .zip or .tar file based on the extension
        if archive_file.endswith('.zip'):
            self.unzip(archive_file, extract_dir)
        elif archive_file.endswith('.tar') or archive_file.endswith('.tar.gz') or archive_file.endswith('.tgz'):
            self.untar(archive_file, extract_dir)
        else:
            print(f"Unsupported archive type: {archive_file}")

    def unzip(self, zip_file, extract_dir):
        """Unzip the specified zip file."""
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)
        print(f"Unzipped {zip_file} to {extract_dir}")

    def untar(self, tar_file, extract_dir):
        """Untar the specified tar or tar.gz/tgz file."""
        with tarfile.open(tar_file, 'r:*') as tar_ref:  # 'r:*' allows for automatic detection of compression
            tar_ref.extractall(extract_dir)
        print(f"Untarred {tar_file} to {extract_dir}")

    def find_txt_files(self, extract_dir):
        """Find and print all files in the directory where the zip was extracted."""
        files = glob.glob(os.path.join(extract_dir, "*_ascend_pt"), recursive=False)

        if files:
            print(f"Found {len(files)} ascend_pt files in {extract_dir}:")
            for txt_file in files:
                print(txt_file)

            call_analyzer(extract_dir, self.dest_dir)
        else:
            print(f"No .txt files found in {extract_dir}")
