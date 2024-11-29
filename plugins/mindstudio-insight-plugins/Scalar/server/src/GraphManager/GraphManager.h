/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef GRAPHMANAGER_H
#define GRAPHMANAGER_H
#include "defs/ConceptDefs.h"
#include <unordered_map>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>
#include <set>
namespace Board::Scalar::Graph {
struct GraphData {
    std::string tag_;
    std::string filePath_;
    std::vector<ScalarPoint> graphData_;
};

class Graph {
public:
    Graph() = default;

    /**
     * @brief constructor of Graph, the graphId and tag is need
     * @param graphId
     * @param tag
     */
    explicit Graph(std::string tag) : tag_(std::move(tag))
    {
    };

    void UpdateData(const std::string &file, std::vector<ScalarPoint> &&data);

    std::optional<GraphData> GetFileData(const std::string &file, uint64_t offset);

    std::vector<std::string> GetDataFiles();


    bool InnerFile(const std::string &file);
private:

    std::string tag_;
    std::set<std::string> dataFiles_;
    std::unordered_map<std::string, std::vector<ScalarPoint>> dataMap_;
};

class GraphManager {
public:
    /**
     * @brief
     * @param tag
     * @param file
     * @param offset
     * @return
     */
    std::optional<GraphData> GetGraphData(const std::string &tag, const std::string &file, uint64_t offset);

    void UpdateGraphData(const std::string &tag, const std::string &file, std::vector<ScalarPoint> &&data);

    std::shared_ptr<Graph> GetGraph(const std::string &tag);

    void Reset();

    std::unordered_map<std::string, std::vector<std::string>> GetAllGraphInfo();

    void GetFileTags(std::string& path, std::set<std::string>& tags);

private:

    bool GraphExits(const std::string &tag);

    std::unordered_map<std::string, std::shared_ptr<Graph>> graphs_;
};
}

#endif //GRAPHMANAGER_H
