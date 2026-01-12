// frontend/src/pages/Keywords.tsx
import React, { useState, useEffect } from 'react';
import { Table, Button, Modal, Form, Input, Select, Switch, message, Space, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import api from '../services/api';

interface Keyword {
  id: string;
  keyword: string;
  match_type: string;
  reply_content: string;
  priority: number;
  is_active: boolean;
}

const Keywords: React.FC = () => {
  const [keywords, setKeywords] = useState<Keyword[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingKeyword, setEditingKeyword] = useState<Keyword | null>(null);
  const [form] = Form.useForm();

  const fetchKeywords = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/keywords/');
      setKeywords(data);
    } catch (error) {
      message.error('获取关键词失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchKeywords();
  }, []);

  const handleSubmit = async (values: any) => {
    try {
      if (editingKeyword) {
        await api.put(`/keywords/${editingKeyword.id}`, values);
        message.success('更新成功');
      } else {
        await api.post('/keywords/', values);
        message.success('创建成功');
      }
      setModalVisible(false);
      form.resetFields();
      setEditingKeyword(null);
      fetchKeywords();
    } catch (error) {
      message.error('操作失败');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/keywords/${id}`);
      message.success('删除成功');
      fetchKeywords();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const columns = [
    { title: '关键词', dataIndex: 'keyword', key: 'keyword' },
    {
      title: '匹配方式',
      dataIndex: 'match_type',
      key: 'match_type',
      render: (type: string) => ({ exact: '精确', contains: '包含', regex: '正则' }[type] || type)
    },
    { title: '回复内容', dataIndex: 'reply_content', key: 'reply_content', ellipsis: true },
    { title: '优先级', dataIndex: 'priority', key: 'priority' },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (active: boolean) => <Switch checked={active} disabled />
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Keyword) => (
        <Space>
          <Button icon={<EditOutlined />} onClick={() => {
            setEditingKeyword(record);
            form.setFieldsValue(record);
            setModalVisible(true);
          }} />
          <Popconfirm title="确认删除?" onConfirm={() => handleDelete(record.id)}>
            <Button icon={<DeleteOutlined />} danger />
          </Popconfirm>
        </Space>
      )
    }
  ];

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => {
          setEditingKeyword(null);
          form.resetFields();
          setModalVisible(true);
        }}>
          添加关键词
        </Button>
      </div>

      <Table columns={columns} dataSource={keywords} rowKey="id" loading={loading} />

      <Modal
        title={editingKeyword ? '编辑关键词' : '添加关键词'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="keyword" label="关键词" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="match_type" label="匹配方式" initialValue="contains">
            <Select options={[
              { value: 'exact', label: '精确匹配' },
              { value: 'contains', label: '包含匹配' },
              { value: 'regex', label: '正则匹配' },
            ]} />
          </Form.Item>
          <Form.Item name="reply_content" label="回复内容" rules={[{ required: true }]}>
            <Input.TextArea rows={4} />
          </Form.Item>
          <Form.Item name="priority" label="优先级" initialValue={0}>
            <Input type="number" />
          </Form.Item>
          <Form.Item name="is_active" label="启用" valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Keywords;