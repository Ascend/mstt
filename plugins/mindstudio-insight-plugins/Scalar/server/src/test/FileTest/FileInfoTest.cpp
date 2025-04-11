/*
* Copyright (c), Huawei Technologies Co., Ltd. 2025-2025.All rights reserved.
 */

#include <gtest/gtest.h>
#include <vector>
#include <random>
#include "FileManager/File.h"
#include "Smoother/IRLowSmoother.h"
#include "TestUtil.h"
using namespace Insight::Scalar;
using namespace Insight::Scalar::FileInfo;
using namespace Insight::UnitTest;

class FileTest : public testing::Test
{

};

TEST_F(FileTest, UpdateData)
{
    auto data = GenerateRandomData({0, 100}, {0.0, 1.0});
    auto file = GetFileInfo("test_file");
    file->UpdateData("train", std::move(data));
    EXPECT_EQ(file->ContainsData("train"), true);
    auto containsTag = file->GetContainsTag();
    EXPECT_EQ(containsTag.size(), 1);
    EXPECT_EQ(containsTag.count("train"), 1);
    auto dataView = file->GetData("train", 0, std::numeric_limits<uint64_t>::max(), DataMode::NORMAL);
    EXPECT_EQ(dataView.size(), 1);
    auto points = dataView[0].GetElements();
    EXPECT_EQ(points.size(), 100);
}

TEST_F(FileTest, ContainsData)
{
    auto file = GetFileInfoWithData("test", "train");
    EXPECT_EQ(file->ContainsData("train"), true);
}

TEST_F(FileTest, ContainsData_not_exist)
{
    auto file = GetFileInfoWithData("test", "train");
    EXPECT_EQ(file->ContainsData("train1"), false);
}

TEST_F(FileTest, GetContainsTag)
{
    auto file = GetFileInfoWithData("test", "train");
    auto tags = file->GetContainsTag();
    EXPECT_EQ(tags.size(), 1);
    EXPECT_EQ(tags.count("train"), 1);
}

TEST_F(FileTest, Token)
{
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(1024, 1024);
    EXPECT_EQ(file->GetTokenCof(), 1024 * 1024* 0.001);
}

TEST_F(FileTest, Token_param_below_zero)
{
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(-10, 1024);
    EXPECT_EQ(file->GetTokenCof(), 1);
    file->UpdateTokenParam(10, -1);
    EXPECT_EQ(file->GetTokenCof(), 1);
    file->UpdateTokenParam(-1, -1);
    EXPECT_EQ(file->GetTokenCof(), 1);
}

TEST_F(FileTest, Token_text_log)
{
    auto file = GetFileInfo("test");
    file->UpdateTokenParam(100, 100);
    file->SetParseDataType(ParseDataType::TEXT_LOG);
    file->UpdateTokenParam(100, 10);
    EXPECT_EQ(file->GetTokenCof(), 100 * 100 * 0.001);
}

TEST_F(FileTest, GetDataNormal)
{
    auto file = GetFileInfoWithData("test", "train", {0, 100}, {0, 1});
    auto dataAll = GetFileData(file, "train");
    EXPECT_EQ(dataAll.size(), 100);
}

TEST_F(FileTest, GetDataNormal_with_range)
{
    auto file = GetFileInfoWithData("test", "train", {0, 50}, {0, 1});
    auto dataAll = GetFileData(file, "train");
    EXPECT_EQ(dataAll.size(), 50);
}

TEST_F(FileTest, GetDataToken)
{
    auto file = GetFileInfoWithData("test", "train");
    file->UpdateTokenParam(100, 100);
    auto data = GetFileData(file, "train", 0, -1, DataMode::TOKEN);
    EXPECT_EQ(data.size(), 100);
}

TEST_F(FileTest, GetDataToken_with_range)
{
    auto file = GetFileInfoWithData("test", "train");
    file->UpdateTokenParam(100, 100);
    auto data = GetFileData(file, "train", 0, 500, DataMode::TOKEN_NORMAL);
    EXPECT_EQ(data.size(), 51);
}

TEST_F(FileTest, GetDataSmoothing)
{
    auto file = GetFileInfoWithData("test", "train");
    auto smootherParam = std::make_unique<IRSmootherParam>();
    smootherParam->weight_ = 0.3;
    file->UpdateSmoothingParam("train", std::move(smootherParam));
    auto data = GetFileData(file, "train", 0, -1, DataMode::SMOOTHING);
    EXPECT_EQ(data.size(), 100);
}