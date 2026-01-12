// frontend/src/pages/Settings.tsx
import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Button, message, Divider } from 'antd';
import api from '../services/api';

const Settings: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      const { data } = await api.get('/settings/');
      form.setFieldsValue(data);
    } catch (error) {
      console.error(error);
    }
  };

  const handleSubmit = async (values: any) => {
    setLoading(true);
    try {
      await api.put('/settings/', values);
      message.success('保存成功');
    } catch (error) {
      message.error('保存失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card title="系统设置">
      <Form form={form} layout="vertical" onFinish={handleSubmit} style={{ maxWidth: 600 }}>
        <Divider orientation="left">API 配置</Divider>

        <Form.Item name="openai_api_key" label="OpenAI API Key">
          <Input.Password placeholder="sk-..." />
        </Form.Item>

        <Divider orientation="left">默认回复</Divider>

        <Form.Item name="default_reply" label="默认兜底回复">
          <Input.TextArea
            rows={3}
            placeholder="当关键词和 GPT 都无法回复时的默认消息"
          />
        </Form.Item>

        <Form.Item name="gpt_system_prompt" label="GPT 系统提示词">
          <Input.TextArea
            rows={5}
            placeholder="自定义 GPT 的角色和回复风格"
          />
        </Form.Item>

        <Divider orientation="left">安全设置</Divider>

        <Form.Item name="new_password" label="修改管理密码">
          <Input.Password placeholder="留空则不修改" />
        </Form.Item>

        <Form.Item>
          <Button type="primary" htmlType="submit" loading={loading}>
            保存设置
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default Settings;