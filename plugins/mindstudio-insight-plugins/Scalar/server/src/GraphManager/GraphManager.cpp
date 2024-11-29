/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#include <algorithm>
#include <optional>
#include "Logger.h"
#include "GraphManager.h"
using namespace Board::Scalar::Graph;

std::optional<GraphData>
Graph::GetFileData(const std::string &file, uint64_t offset)
{
    GraphData data;
    data.tag_ = tag_;
    data.filePath_ = file;
    if (!InnerFile(file)) {
        return data;
    }
    auto &dataSrc = dataMap_[file];
    offset = offset > dataSrc.size() ? dataSrc.size() : offset;
    std::copy(dataSrc.begin() + static_cast<int64_t>(offset), dataSrc.end(), std::back_inserter(data.graphData_));
    return data;
}

void Graph::UpdateData(const std::string &file, std::vector<ScalarPoint> &&data)
{
    if (!InnerFile(file)) {
        dataFiles_.insert(file);
        dataMap_[file].clear();
    }
    auto &dst = dataMap_[file];
    std::move(data.begin(), data.end(), std::back_inserter(dst));
}

bool Graph::InnerFile(const std::string &file)
{
    return dataFiles_.count(file) != 0;
}

std::vector<std::string> Graph::GetDataFiles()
{
    std::vector<std::string> res;
    std::copy(dataFiles_.begin(), dataFiles_.end(), std::back_inserter(res));
    return res;
}

std::optional<GraphData> GraphManager::GetGraphData(const std::string &tag, const std::string &file, uint64_t offset)
{
    if (!GraphExits(tag)) {
        LOG(LogRank::Error) << "Get data failed, no such graph, tag:" << tag;
        return std::nullopt;
    }
    std::shared_ptr<Graph> graph = GetGraph(tag);
    return graph->GetFileData(file, offset);
}

void GraphManager::UpdateGraphData(const std::string &tag, const std::string &file, std::vector<ScalarPoint> &&data)
{
    if (!GraphExits(tag)) {
        auto graph = std::make_shared<Graph>(tag);
        graphs_.emplace(tag, graph);
    }
    std::shared_ptr<Graph> graph = GetGraph(tag);
    if (graph) {
        return graph->UpdateData(file, std::move(data));
    }
}

std::shared_ptr<Graph> GraphManager::GetGraph(const std::string &tag)
{
    if (!GraphExits(tag)) {
        return nullptr;
    }
    return graphs_.at(tag);
}

bool GraphManager::GraphExits(const std::string &tag)
{
    return graphs_.find(tag) != graphs_.end();
}
void GraphManager::Reset()
{
    graphs_.clear();
}
std::unordered_map<std::string, std::vector<std::string>> GraphManager::GetAllGraphInfo()
{
    std::unordered_map<std::string, std::vector<std::string>> res;
    for (const auto &[tag, graph] : graphs_) {
        res[tag] = graph->GetDataFiles();
    }
    return res;
}
void GraphManager::GetFileTags(std::string &path, std::set<std::string> &tags)
{
    for(auto& [tag, graph] : graphs_) {
        if (graph->InnerFile(path)) {
            tags.insert(tag);
        }
    }
}
