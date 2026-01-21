import React from 'react';
import Sidebar from '../components/Sidebar';
import ChatArea from '../components/ChatArea';

function Dashboard() {
    return (
        <div className="dashboard">
            <Sidebar />
            <ChatArea />
        </div>
    );
}

export default Dashboard;
