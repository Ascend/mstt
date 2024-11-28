from dataclasses import dataclass, field
from typing import List

@dataclass
class InitProcessGroupStat:
    global_group_init: float = None
    sub_group_init: List[float] = field(default_factory=list) #wait time, transfer time
    def sum_transfer_time(self):
        return self.global_group_init + self.sub_group_init[1]
    
    def to_str_list(self):
        #master rank
        str_list = ['[InitPGStat]:']
        str_list.append('  global group init: %f seconds:' % self.global_group_init)
        str_list.append('  sub group init: %f seconds:' % self.sub_group_init[1])
        return str_list 

#杂项通信：gather file size, broad splits
#这里只统计纯通信的时长，
@dataclass
class ComStat:
    gather_file_size: List[float] = field(default_factory=list)
    broad_splits: List[float] = field(default_factory=list)
    gather_file_splits: List[List[float]] = field(default_factory=list)
    def sum_transfer_time(self):
        return self.gather_file_size[1] + self.broad_splits[1]
    
    def to_str_list(self):
        #master rank
        str_list = ['[ComStat]:']
        str_list.append('  gather file size: %f seconds:' % self.gather_file_size[1])
        str_list.append('  broad splits: %f seconds:' % self.broad_splits[1])
        file_split_times = [t[1] for t in self.gather_file_splits]
        str_list.append('  gather file splits: %s seconds:' % file_split_times)
        return str_list 

#记录memory_on_chip刷到RAM，以及RAM刷到disk的时间，slave node读文件的时间也包括进去
#问题： 对于master node而言， gather file size, 以及gather file split的时候如何排除slave node读文件的影响？ 对于slave node而言，gather file的时候如何排除master node的影响？(通过dist.barrier似乎可以排除)
@dataclass
class DiskStat:
    #For every master node rank
    # 对于每个file split里，每个rank数据的显存时间和ram_disk传输时间
    memory_on_chip: List[List[float]] = field(default_factory=list)
    ram_disk: List[List[float]] = field(default_factory=list)
    
    #对于每个rank的
    concat_file: List[float] = field(default_factory=list)
    hash_output_file: List[float] = field(default_factory=list)
    
    #For every slave node
    #每个split单独加载耗时
    read_input_file_splits: List[float] = field(default_factory=list)
    hash_input_file: float = None
    
    def to_str_list(self):
        #master rank
        str_list = ['[DiskStat]:']
        if len(self.memory_on_chip) > 0:
            for memory_on_chip, ram_disk in zip(self.memory_on_chip, self.ram_disk):
                str_list.append('  File Split: ')
                str_list.append('    hdm_ram time: %s' % memory_on_chip)
                str_list.append('    ram_disk time: %s' % ram_disk)
            str_list.append('  concat file time for slave ranks: %s' % self.concat_file)
            str_list.append('  verify file hash time for slave ranks: %s' % self.hash_output_file)
            
        #slave node
        else:
            str_list.append('  hash file time: %s' % self.hash_input_file)
            str_list.append('  read file split times: %s' % self.read_input_file_splits)

        return str_list 
        

@dataclass
class TimeStat:
    init_pg_stat: InitProcessGroupStat = field(default_factory=InitProcessGroupStat)
    com_stat: ComStat = field(default_factory=ComStat)
    disk_stat: DiskStat = field(default_factory=DiskStat) 

    #print it for logging, 应当区分master node rank与slave node。
    def to_string(self):
        str_list = ['[TimeStat]:']
        str_list.extend('  %s' %s for s in self.init_pg_stat.to_str_list())
        str_list.extend('  %s' %s for s in self.com_stat.to_str_list())
        str_list.extend('  %s' %s for s in self.disk_stat.to_str_list())
        return '\n'.join(str_list)
