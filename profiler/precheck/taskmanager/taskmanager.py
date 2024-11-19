import sys
import os
import logging
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyze.advisor import advisor_adaptor
from analyze.module1 import module1
from profiler.prof_common.path_manager import PathManager

logger = logging.getLogger()

class TaskManager:
    ADVISOR='advisor'
    MODULE1='module1'
    supported_analyzer = {
        ADVISOR : advisor_adaptor,
        MODULE1 : module1,
    }

    all_analyzer = list(supported_analyzer.keys())

    @staticmethod
    def add_analyzer(analyzer, analyzer_class):

        if analyzer not in TaskManager.supported_analyzer:
            TaskManager.supported_analyzer[analyzer] = analyzer_class

    @staticmethod
    def get_analyzer(analyzer):
        return TaskManager.supported_analyzer.get(analyzer)

    def get_result(analyzer, input_profiling_path, output_path):

        if analyzer not in TaskManager.all_analyzer:
            logger.error("Error analyzer %s, supported analyzer are %s",analyzer ,TaskManager.all_analyzer)
            raise ValueError("Error analyzer %s, supported analyzer are %s",analyzer ,TaskManager.all_analyzer )
        
        input_profiling_path = PathManager.get_realpath(input_profiling_path)
        output_path = PathManager.get_realpath(output_path)
        try:
            analyze = TaskManager.get_analyzer(analyzer)
            analyzer_instance = analyze()
            result = analyzer_instance.analyze(input_profiling_path=input_profiling_path, output_path=output_path)
            
        except Exception as e:
            logger.error("%s is skipped when an exception is encountered. The exception is as follows: %s", analyzer, e)


import argparse


def get_args():
    parser = argparse.ArgumentParser(description="Profiler task manager")

    # Add command-line arguments
    parser.add_argument('--input_profiling_path', type=str,
                        default=os.path.abspath("/root/x50044411_test_dir/result/"),
                        help="Path to the input profiling data")
    parser.add_argument('--output_path', type=str, default=os.path.abspath('../result'),
                        help="Path to store the output results")

    return parser.parse_args()


if __name__ == "__main__":
    try:
        # Get arguments from the command line
        args = get_args()

        # Use the command-line arguments or the default values
        input_profiling_path = args.input_profiling_path
        output_path = args.output_path

        print(f"Input Profiling Path: {input_profiling_path}")
        print(f"Output Path: {output_path}")

        # Access all analyzers from the TaskManager
        all_analyzer = TaskManager.all_analyzer
        print(f"Analyzers: {all_analyzer}")

        # Loop through all analyzers and fetch the results
        for analyzer in all_analyzer:
            TaskManager.get_result(analyzer=analyzer, input_profiling_path=input_profiling_path,
                                   output_path=output_path)

    except RuntimeError as e:
        print(f"[ERROR] {e}")
        