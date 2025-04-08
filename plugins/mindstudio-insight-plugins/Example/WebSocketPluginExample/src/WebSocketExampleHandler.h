/*
* Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
 */
#ifndef WEBSOCKETEXAMPLEHANDLER_H
#define WEBSOCKETEXAMPLEHANDLER_H
#include "ModuleRequestHeadler.h"

namespace Insight::Example {
class WebSocketExampleHandler:public Dic::Module::ModuleRequestHandler {
public:
    WebSocketExampleHandler();
    ~WebSocketExampleHandler() override = default;
    void HandleRequest(std::unique_ptr<Dic::Protocol::Request> requestPtr) override;
};


}


#endif //WEBSOCKETEXAMPLEHANDLER_H
