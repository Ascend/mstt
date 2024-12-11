import unittest
import sys
import os
python_stdlib_path = os.path.dirname(os.__file__)
if python_stdlib_path not in sys.path:
    sys.path.append(python_stdlib_path)
from transformers import AutoTokenizer
import json
import os
import argparse
import struct
import numpy as np

import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AnomalyDataWriter:
    def __init__(self, tokenizer_path, dataset_config_path, anormal_json_path, output_path):
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_path)
        self.file_path = dataset_config_path
        self.anormal_json_path = anormal_json_path
        self.output_path = output_path
        
        self.cleaned_content, self.bin_files, self.idx_files = self._parse_dataset_config()

    def _parse_dataset_config(self):
        with open(self.file_path, 'r') as file:
            content = file.read().strip().split('\n')
        
        cleaned_content = [line[2:] for line in content]
        bin_files = [f"{path}.bin" for path in cleaned_content]
        idx_files = [f"{path}.idx" for path in cleaned_content]
        
        return cleaned_content, bin_files, idx_files

    def parse_json_files(self):
        result_list = []
        json_files = [f for f in os.listdir(self.anormal_json_path) if f.endswith('.json')]

        for json_file in json_files:
            json_file_path = os.path.join(self.anormal_json_path, json_file)

            with open(json_file_path, 'r', encoding='utf-8') as file:
                content = json.load(file)
                dataset_ids = content.get("dataset_id", [])
                document_ids = content.get("document_ids", [])
                micro_batch_ids = content.get("micro_batch_ids", [])

                json_data = {"json_file": json_file, "items": []}

                if len(dataset_ids) != len(document_ids) or len(dataset_ids) != len(micro_batch_ids):
                    logging.warning(f"Mismatch in lengths of dataset_ids, document_ids, and micro_batch_ids in {json_file}")
                    continue

                for dataset_id_list, document_id_list, micro_batch_id_list in zip(dataset_ids, document_ids, micro_batch_ids):
                    item_data = {"dataset_ids": [], "document_ids": []}
                    
                    if not isinstance(micro_batch_id_list, list):
                        micro_batch_id_list = [micro_batch_id_list]

                    for dataset_id, document_ids_in_dataset, micro_batch_id in zip(dataset_id_list, document_id_list, micro_batch_id_list):
                        if micro_batch_id != 1:
                            continue
                        valid_document_ids = [doc_id for doc_id in document_ids_in_dataset if doc_id != -100]
                        item_data["dataset_ids"].append(dataset_id)
                        item_data["document_ids"].append(valid_document_ids)

                    if item_data["dataset_ids"] and item_data["document_ids"]:
                        json_data["items"].append(item_data)

                if json_data["items"]:
                    result_list.append(json_data)

        return result_list

    def parse_idx_file(self, idx_path):
        with open(idx_path, 'rb') as stream:
            header = stream.read(9)
            if header != b"MMIDIDX\x00\x00":
                raise ValueError(f"Invalid header in {idx_path}")
            
            version = struct.unpack('<Q', stream.read(8))[0]
            if version != 1:
                raise ValueError(f"Invalid version in {idx_path}")

            dtype_map = {
                1: np.uint8, 2: np.int8, 3: np.int16, 4: np.int32, 5: np.int64, 
                6: np.float64, 7: np.float32, 8: np.uint16
            }
            dtype = dtype_map[struct.unpack('<B', stream.read(1))[0]]

            sequence_count = struct.unpack('<Q', stream.read(8))[0]
            document_count = struct.unpack('<Q', stream.read(8))[0]

            sequence_lengths = np.frombuffer(stream.read(sequence_count * 4), dtype=np.int32)
            sequence_pointers = np.frombuffer(stream.read(sequence_count * 8), dtype=np.int64)
            document_indices = np.frombuffer(stream.read(document_count * 8), dtype=np.int64)

            sequence_modes = np.frombuffer(stream.read(sequence_count), dtype=np.int8) if True else None

        return {
            'dtype': dtype,
            'sequence_count': sequence_count,
            'document_count': document_count,
            'sequence_lengths': sequence_lengths,
            'sequence_pointers': sequence_pointers,
            'document_indices': document_indices,
            'sequence_modes': sequence_modes
        }

    def process_files(self):
        dataset_document_list = self.parse_json_files()

        for dataset_document in dataset_document_list:
            anormal_json_path = dataset_document["json_file"].split(".")[0]
            for i, item in enumerate(dataset_document["items"]):
                for dataset_id_value, document_ids in zip(item["dataset_ids"], item["document_ids"]):
                    bin_file_path = self.bin_files[dataset_id_value]
                    idx_file_path = self.idx_files[dataset_id_value]

                    parse_data = self.parse_idx_file(idx_file_path)

                    for doc in document_ids:
                        start_offset = parse_data['sequence_pointers'][doc]
                        end_offset = parse_data['sequence_pointers'][doc + 1] if doc + 1 < len(parse_data['sequence_pointers']) else None

                        with open(bin_file_path, 'rb') as f:
                            data_content = f.read()
                            selected_data = data_content[start_offset:end_offset] if end_offset else None

                            item_size = 4
                            num_items = len(selected_data) // item_size if selected_data else 0
                            items = [struct.unpack('i', selected_data[i*item_size:(i+1)*item_size])[0] if selected_data else None for i in range(num_items)]

                            decoded_text = self.tokenizer.decode(items) if items else ""

                            output_path = os.path.join(self.output_path, anormal_json_path, str(i))
                            os.makedirs(output_path, exist_ok=True)

                            output_file_name = os.path.join(output_path, f"output_{dataset_id_value}_{doc}.txt")
                            logging.info(f"Writing to {output_file_name}")

                            with open(output_file_name, 'w', encoding='utf-8') as output_file:
                                output_file.write(decoded_text)


def main():
    parser = argparse.ArgumentParser(description='Process some integers.')
    parser.add_argument("-t", "--tokenizer_path", type=str, required=True, help='Path to the tokenizer')
    parser.add_argument("-d", '--dataset_config_path', type=str, required=True, help='Path to the dataset config file')
    parser.add_argument("-j", '--anormal_json_path', type=str, required=True, help='Path to the anormal json containing JSON files')
    parser.add_argument("-o", '--output_path', type=str, required=True, help='Output path')

    args = parser.parse_args()

    processor = AnomalyDataWriter(
        tokenizer_path=args.tokenizer_path,
        dataset_config_path=args.dataset_config_path,
        anormal_json_path=args.anormal_json_path,
        output_path=args.output_path
    )
    processor.process_files()

if __name__ == "__main__":
    main()
