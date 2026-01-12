// frontend/src/layouts/AdminLayout.tsx
import React from 'react';
import { Layout, Menu } from 'antd';
import { MessageOutlined, TagsOutlined, SettingOutlined } from '@ant-design/icons';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';

const { Header, Sider, Content } = Layout;

const AdminLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    { key: '/admin/keywords', icon: <TagsOutlined />, label: '关键词管理' },
    { key: '/admin/messages', icon: <MessageOutlined />, label: '消息记录' },
    { key: '/admin/settings', icon: <SettingOutlined />, label: '系统设置' },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider>
        <div style={{ height: 32, margin: 16, color: 'white', textAlign: 'center', fontSize: 18 }}>
          IG Bot
        </div>
        <Menu
          theme="dark"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 16px' }}>
          <h2 style={{ margin: 0 }}>Instagram 自动回复机器人</h2>
        </Header>
        <Content style={{ margin: 16, padding: 16, background: '#fff' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AdminLayout;