import os
import site
from msprobe.core.common.file_check import change_mode
from msprobe.core.common.const import FileCheckConst
from msprobe.core.common.log import logger


def create_symlink():
    create_single_symlink(link_rel_path="msit_llm", source_rel_path="msprobe/msit/msit/components/llm/msit_llm")
    create_single_symlink(link_rel_path="components", source_rel_path="msprobe/msit/msit/components")


def create_single_symlink(link_rel_path, source_rel_path):
    site_package_dir = site.getsitepackages()[0]
    try:
        link_path = os.path.join(site_package_dir, link_rel_path)
        if os.path.exists(link_path):
            os.remove(link_path)
        if os.path.islink(link_path):
            os.unlink(link_path)
        source_path = os.path.join(site_package_dir, source_rel_path)
        os.symlink(source_path, link_path)
        change_mode(link_path, FileCheckConst.DATA_DIR_AUTHORITY)
        logger.info("msit_llm link added successfully.")
    except FileNotFoundError:
        logger.error("Source folder does not exist before create symlink.")
    except PermissionError:
        logger.error("Permission denied when trying to create the symlink.")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
