/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

mod cross_count;
mod init_order;
mod subgraph;

use std::ops::Range;

use crate::{Graph, Key, EMPTY_KEY};

impl Graph {
    pub fn order(&mut self) -> Option<()> {
        let mut matrix = self.init_order()?;
        self.assign_order(&matrix);

        let mut best_cc = f64::INFINITY;
        let mut best: Vec<Vec<Key>> = Vec::new();

        let mut last_best = 0;
        loop {
            if last_best >= 4 {
                break;
            }

            matrix = self.key_matrix();
            let cc = self.cross_count(&mut matrix) as f64;

            if cc < best_cc {
                last_best = 0;
                best = matrix;
                best_cc = cc;
            } else {
                last_best += 1;
            }
        }

        self.assign_order(&best)
    }

    fn assign_order(&mut self, matrix: &[Vec<Key>]) -> Option<()> {
        for keys in matrix {
            for (i, key) in keys.iter().enumerate() {
                self.node_mut(key)?.order = Some(i);
            }
        }

        None
    }
}
