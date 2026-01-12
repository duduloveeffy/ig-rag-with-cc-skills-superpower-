// frontend/src/pages/Messages.tsx
import React, { useState, useEffect } from 'react';
import { List, Card, Tag, Typography, Empty } from 'antd';
import api from '../services/api';

const { Text } = Typography;

interface Message {
  id: string;
  ig_user_id: string;
  ig_username: string;
  direction: 'in' | 'out';
  content: string;
  reply_source: string;
  created_at: string;
}

interface Conversation {
  ig_user_id: string;
  ig_username: string;
  last_message: string;
  last_message_time: string;
  message_count: number;
}

const Messages: React.FC = () => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [selectedUser, setSelectedUser] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConversations();
  }, []);

  const fetchConversations = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/messages/conversations');
      setConversations(data);
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMessages = async (userId: string) => {
    setSelectedUser(userId);
    try {
      const { data } = await api.get('/messages/', { params: { ig_user_id: userId } });
      setMessages(data);
    } catch (error) {
      console.error(error);
    }
  };

  const sourceColors: Record<string, string> = {
    keyword: 'green',
    gpt: 'blue',
    manual: 'orange'
  };

  return (
    <div style={{ display: 'flex', gap: 16, height: 'calc(100vh - 200px)' }}>
      <Card title="对话列表" style={{ width: 300 }} loading={loading}>
        {conversations.length === 0 ? (
          <Empty description="暂无对话" />
        ) : (
          <List
            dataSource={conversations}
            renderItem={(conv) => (
              <List.Item
                onClick={() => fetchMessages(conv.ig_user_id)}
                style={{
                  cursor: 'pointer',
                  background: selectedUser === conv.ig_user_id ? '#e6f7ff' : undefined,
                  padding: 8,
                  borderRadius: 4
                }}
              >
                <List.Item.Meta
                  title={conv.ig_username || conv.ig_user_id}
                  description={
                    <Text ellipsis style={{ width: 200 }}>{conv.last_message}</Text>
                  }
                />
              </List.Item>
            )}
          />
        )}
      </Card>

      <Card title="消息详情" style={{ flex: 1, overflow: 'auto' }}>
        {!selectedUser ? (
          <Empty description="请选择一个对话" />
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {messages.map((msg) => (
              <div
                key={msg.id}
                style={{
                  alignSelf: msg.direction === 'out' ? 'flex-end' : 'flex-start',
                  maxWidth: '70%'
                }}
              >
                <Card
                  size="small"
                  style={{
                    background: msg.direction === 'out' ? '#1890ff' : '#f0f0f0',
                    color: msg.direction === 'out' ? 'white' : 'inherit'
                  }}
                >
                  <p style={{ margin: 0 }}>{msg.content}</p>
                  {msg.direction === 'out' && msg.reply_source && (
                    <Tag color={sourceColors[msg.reply_source]} style={{ marginTop: 4 }}>
                      {msg.reply_source}
                    </Tag>
                  )}
                </Card>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {new Date(msg.created_at).toLocaleString()}
                </Text>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default Messages;