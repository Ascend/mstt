from mindspore import nn, ops
from mindspore.communication import init, get_rank
import mindspore as ms
import inspect
import os
import time
import re
import json
import atexit
from msprobe.mindspore.common.log import logger
from msprobe.core.common.const import Const as CoreConst


CONSTRUCT_FILE_NAME = "construct.json"
DEFAULT_RANK_DIR = "rank0"

def generate_file_path(dump_path, cell_prefix, suffix, io_type, index):
    step_path = os.path.join(dump_path, "{step}")
    rank_path = os.path.join(step_path, "{rank}")
    data_path = os.path.join(rank_path, CoreConst.DUMP_TENSOR_DATA)
    file_name = CoreConst.SEP.join([cell_prefix, suffix, io_type, str(index)])
    return os.path.join(data_path, file_name)


def partial_func(func, dump_path, cell_prefix, index, io_type):
    def newfunc(*args, **kwargs):
        return func(dump_path, cell_prefix, index, io_type, *args, **kwargs)
    return newfunc


def clip_gradient(dump_path, cell_prefix, index, io_type, dx):
    if io_type == CoreConst.OUTPUT:
        ops.TensorDump()(generate_file_path(dump_path, cell_prefix, CoreConst.BACKWARD, io_type, index), dx)
    if io_type == CoreConst.INPUT:
        ops.TensorDump("in")(generate_file_path(dump_path, cell_prefix, CoreConst.BACKWARD, io_type, index), dx)
    return dx


def cell_construct_wrapper(func, self):
    def new_construct(self, *args, **kwargs):
        new_args = []
      
        # The inputs of the cell.
        for index, item in enumerate(args):
            if self.data_mode == "backward" or self.data_mode == "all":
                if ops.is_tensor(item):
                    item = self.input_clips[index](item)
            if self.data_mode == "forward" or self.data_mode == "all":
                if ops.is_tensor(item):
                    ops.TensorDump("in")(generate_file_path(self.dump_path, self.cell_prefix, CoreConst.FORWARD, CoreConst.INPUT, index), item)
            new_args.append(item)

        out = func(*new_args, **kwargs)

        # The outputs of the cell.
        if isinstance(out, tuple):
            for index, item in enumerate(out):
                if self.data_mode == "backward" or self.data_mode == "all":
                    if ops.is_tensor(item):
                        item = self.output_clips[index](item)
                if self.data_mode == "forward" or self.data_mode == "all":
                    if ops.is_tensor(item):
                        ops.TensorDump()(generate_file_path(self.dump_path, self.cell_prefix, CoreConst.FORWARD, CoreConst.OUTPUT, index), item)
        else:
            if self.data_mode == "backward" or self.data_mode == "all":
                out = self.output_clips[0](out)
            if self.data_mode == "forward" or self.data_mode == "all":
                ops.TensorDump()(generate_file_path(self.dump_path, self.cell_prefix, CoreConst.FORWARD, CoreConst.OUTPUT, 0), out)

        return out

    return new_construct.__get__(self, type(self))


def rename_filename(path):
    # Get all the file names in the folder and sort them by the number after "_".
    filenames = os.listdir(path)
    pattern = re.compile(rf'{CoreConst.REPLACEMENT_CHARACTER}(\d+){CoreConst.NUMPY_SUFFIX}$')
    filenames.sort(key=lambda x: int(pattern.findall(x)[0]))

    filename_dict = {}
    for filename in filenames:
        match = re.search(rf"{CoreConst.CELL}{CoreConst.SEP}(.*?){CoreConst.SEP}({CoreConst.INPUT}|{CoreConst.OUTPUT}){CoreConst.SEP}",filename)
        mid_field = match.group(1)
  
        if mid_field in filename_dict:
            filename_dict[mid_field].append(filename)
        else:
            filename_dict[mid_field] = [filename]

    # Change the file name and add the sequence number of the cell that is repeatedly called.
    for mid_field, filename_list in filename_dict.items():
        last_second_index = filename_list[0].rfind(CoreConst.REPLACEMENT_CHARACTER, 0, filename_list[0].rfind(CoreConst.REPLACEMENT_CHARACTER))
        first_file_sub = filename_list[0][:last_second_index]
        index_list = []
        for index, filename in enumerate(filename_list):
            if first_file_sub in filename:
                index_list.append(index)
        index_list.append(len(filename_list))
      
        for i in range(len(index_list) - 1):
            start_index = index_list[i]
            end_index = index_list[i + 1]
            for j in range(start_index, end_index):
                if CoreConst.FORWARD_PATTERN in filename_list[j]:
                    newFileName = filename_list[j].replace(CoreConst.FORWARD_PATTERN, CoreConst.FORWARD_PATTERN + str(i) + CoreConst.SEP)
                if CoreConst.BACKWARD_PATTERN in filename_list[j]:
                    newFileName = filename_list[j].replace(CoreConst.BACKWARD_PATTERN, CoreConst.BACKWARD_PATTERN + str(i) + CoreConst.SEP)
                os.rename(os.path.join(path,filename_list[j]), os.path.join(path,newFileName))
    logger.info(f"==========The rename_filename phase is Finished!==========")


# Extract the field between the first "." and the third to last ".", i.e. {cell_name}
def get_cell_name(str):
    parts = str.split(CoreConst.SEP)
    if len(parts) < 4:
        return None
    start_index = 1
    end_index = len(parts) - 3
    return CoreConst.SEP.join(parts[start_index:end_index])


construct={}
def get_construct(cell_list):
    parent_cell_Stack = []
    for cell in cell_list:
        cell_name = get_cell_name(cell)
        found_flag = False
        for parent_cell in reversed(parent_cell_Stack):
            parent_cell_name = get_cell_name(parent_cell)
            if (parent_cell_name in cell_name) and (parent_cell_name != cell_name):
                construct.update({cell: parent_cell})
                found_flag = True
                break
        if not found_flag:
            construct.update({cell: None})
        parent_cell_Stack.append(cell)


def generate_construct(path):
    global construct
    # Get all the file names in the folder and sort them by the number after "_".
    filenames = os.listdir(path)
    pattern = re.compile(rf'{CoreConst.REPLACEMENT_CHARACTER}(\d+){CoreConst.NUMPY_SUFFIX}$')
    filenames.sort(key=lambda x: int(pattern.findall(x)[0]))

    cell_list = []
    for filename in filenames:
        match = re.search(rf"({CoreConst.CELL}{CoreConst.SEP}).*?(?={CoreConst.SEP}(?:{CoreConst.INPUT}{CoreConst.SEP}|{CoreConst.OUTPUT}{CoreConst.SEP}))", filename)
        mid_field = match.group(0)
        if mid_field not in cell_list:
            cell_list.append(mid_field)

    get_construct(cell_list)

    # Generate JSON file
    rank_dir = os.path.dirname(path)
    json_path = os.path.join(rank_dir, CONSTRUCT_FILE_NAME)
    with open(json_path, "w") as f:
        json.dump(construct, f, indent=1)

    # Clear 'construct' and continue processing data for the next path
    construct={}
    logger.info(f"==========The genarete_construct phase is Finished!==========")

################################################################
def generate_dump_info(npy_path):
    pass

def generate_stack_info(npy_path):
    pass
################################################################

def process(dump_path):
    time.sleep(10)
    rank_id = os.environ.get('RANK_ID')
    rank_dir = DEFAULT_RANK_DIR
    if rank_id != None:
        rank_dir = CoreConst.RANK + str(rank_id)

    step_dir_list = os.listdir(dump_path)
    for step_dir in step_dir_list:
        step_path = os.path.join(dump_path, step_dir)
        rank_path = os.path.join(step_path, rank_dir)
        npy_path = os.path.join(rank_path, CoreConst.DUMP_TENSOR_DATA)
        rename_filename(npy_path)
        generate_construct(npy_path)
        generate_dump_info(npy_path)
        generate_stack_info(npy_path)


def start(net=None, dump_path="./", data_mode=CoreConst.ALL):
    if net == None:
        return
    for name, cell in net.cells_and_names():
        if name == "":
            continue
        else:
            cell.cell_prefix = CoreConst.SEP.join([CoreConst.CELL, name, cell.__class__.__name__])

        cell.construct = cell_construct_wrapper(cell.construct, cell)
        logger.info(f"Cell {name}: construct function is wrapped!")
        cell.dump_path = dump_path
        cell.data_mode = data_mode
        cell.input_clips = []
        cell.output_clips = []
        # It is assumed that each cell has a maximum of 50 outputs and 50 inputs.
        for i in range(50):
            cell.input_clips.append(ops.InsertGradientOf(partial_func(clip_gradient, cell.dump_path, cell.cell_prefix, i, CoreConst.INPUT)))
            cell.output_clips.append(ops.InsertGradientOf(partial_func(clip_gradient, cell.dump_path, cell.cell_prefix, i, CoreConst.OUTPUT)))

    logger.info(f"==========The cell_dump_process_start phase is Finished!==========")
    atexit.register(process, dump_path=dump_path)
