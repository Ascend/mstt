/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import { observer } from 'mobx-react';
import React, { useEffect, useState } from 'react';
import {
    Button,
    Checkbox,
    Form,
    message,
    Modal,
    Tree,
} from 'antd';
import { creatPollRequest, type PollRequest } from '@/utils/pollRequest';
import { type LossShowInfo } from '@/entity/lossShow';
import {
    getFileTree,
    type FileTreeItem,
    importFile,
    getNewFile,
    type NewFileResponseBody,
} from '@/api/lossApi';
import type { Key } from 'antd/es/table/interface';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';

const isProduction = import.meta.env.VITE_MODE === 'production';

interface DataNode {
    title: string;
    key: string;
    isLeaf?: boolean;
    children?: DataNode[];
};

let getChartsDataPoll: PollRequest;
const clearPollRequest = () => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
};
const pollRequest = (f: ((data: any) => any) = () => { }) => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
    getChartsDataPoll = creatPollRequest(10000, getNewFile, f);
};

eventBus.on('removeFile', clearPollRequest);

export const UpLoadFile = observer(({ lossShowInfo, callback }:
    { lossShowInfo: LossShowInfo; callback?: () => any }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [showModal, setShowModal] = useState(false);
    const [path, setPath] = useState('');

    const handleOk = () => {
        if (path.length === 0) {
            return;
        }
        request(path);
        setShowModal(false);
    };

    const handleCancel = () => {
        setShowModal(false);
    };

    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            lossShowInfo.modifyNewFileList(body.data);
            getChartsDataPoll.clear();
        }
    };

    const request = async (path: string) => {
        const { result, msg, body } = await importFile({
            pathList: [path],
            append: false,
        });
        if (!result) {
            message.error(msg);
            return;
        }
        pollRequest(handleData);
        lossShowInfo.clearFileList();
        lossShowInfo.addFile(body.data);
        if (callback !== undefined) {
            callback();
        }
    };

    const onClick = () => {
        setShowModal(true);
    };

    useEffect(() => {
        eventBus.on('importFile', request);
        return () => {
            eventBus.off('importFile', request);
        };
    });

    return <>
        {!isProduction && <>
            <Button type="primary" onClick={onClick}>{t('importFile')}</Button>
            <Modal title={t('fileExplorer')} open={showModal} onOk={handleOk} onCancel={handleCancel} maskClosable={false} destroyOnClose={true}>
                <FileTree setPath={setPath} />
            </Modal>
        </>}
    </>;
});

const FileTree = ({ setPath }: { setPath: (path: string) => void }): JSX.Element => {
    const [treeData, setTreeData] = useState([] as DataNode[]);

    const updateTreeData = (list: DataNode[], key: React.Key, children: DataNode[]): DataNode[] => {
        return list.map((node: DataNode) => {
            if (node.key === key) {
                return {
                    ...node,
                    children,
                };
            }
            if (node.children) {
                return {
                    ...node,
                    children: updateTreeData(node.children, key, children),
                };
            }
            return node;
        });
    };

    const getFileList = async (path: string) => {
        const { result, msg, body } = await getFileTree({ path });
        if (!result) {
            message.error(msg);
            return [];
        }
        const children: DataNode[] = [];
        body.childrenFolders.forEach((item: FileTreeItem) => {
            children.push({
                title: item.name,
                key: item.path,
                isLeaf: false,
            });
        });
        body.childrenFiles.forEach((item: FileTreeItem) => {
            children.push({
                title: item.name,
                key: item.path,
                isLeaf: true,
            });
        });
        if (path === '') {
            setTreeData(children);
        } else {
            setTreeData((origin) => updateTreeData(origin, path, children));
        }
    };

    const onLoadData = async (node: DataNode): Promise<void> => {
        if (node.children !== undefined) {
            return;
        }
        const path = node.key;
        getFileList(path);
    };

    const onSelect = (_selectedKeys: Key[], { node }: { node: DataNode }) => {
        setPath(node.key);
    };

    useEffect(() => {
        getFileList('');
    }, []);

    return <div style={{ maxHeight: 500, minHeight: 200, overflow: 'auto' }}>
        <Tree.DirectoryTree loadData={onLoadData} treeData={treeData} onSelect={onSelect} style={{ width: 'max-content', minWidth: '100%' }} />
    </div>;
};

export const PollGetNewFile = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [showModal, setShowModal] = useState(false);
    const [form] = Form.useForm();

    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            lossShowInfo.modifyNewFileList(body.data);
            getChartsDataPoll.clear();
        }
    };

    const handleOk = async () => {
        const pathList: string[] = [];
        const chackFile = form.getFieldsValue();
        Object.keys(chackFile).forEach(key => {
            chackFile[key].forEach((path: string) => {
                pathList.push(`${key}/${path}`);
            });
        });
        if (pathList.length === 0) {
            setShowModal(false);
            pollRequest(handleData);
            return;
        }
        const { result, msg, body } = await importFile({
            pathList,
            append: true,
        });
        if (!result) {
            message.error(msg);
            return;
        }
        lossShowInfo.addFile(body.data);
        setShowModal(false);
        pollRequest(handleData);
    };

    const handleCancel = () => {
        setShowModal(false);
        pollRequest(handleData);
    };

    useEffect(() => {
        pollRequest(handleData);
    }, []);

    useEffect(() => {
        if (lossShowInfo.newFileList.length > 0) {
            setShowModal(true);
            if (getChartsDataPoll) {
                getChartsDataPoll.clear();
            }
        }
    }, [lossShowInfo.newFileList]);

    return <Modal title={t('folderChange')} open={showModal} onOk={handleOk}
        onCancel={handleCancel} maskClosable={false}>
        <Form form={form} className="pollGetNewFileForm">
            {
                lossShowInfo.newFileList.map(item => (
                    <div key={item.dir}>
                        <div className="dir">{item.dir}</div>
                        <Form.Item name={item.dir} style={{ margin: 0, marginLeft: 10 }}>
                            <Checkbox.Group options={item.fileList} className="checkboxGroup" />
                        </Form.Item>
                    </div>
                ))
            }
        </Form>
    </Modal>;
});
