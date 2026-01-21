import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';

function Sidebar() {
    const { user, logout } = useAuth();
    const [showProfile, setShowProfile] = useState(false);

    const handleLogout = () => {
        logout();
    };

    return (
        <div className="sidebar">
            <div className="sidebar-header">
                <h2>askFMI</h2>
                <button className="new-chat-btn">+ New chat</button>
            </div>

            <div className="sidebar-content">
                <div className="chat-history">
                    {/* placeholder for chat history - will be populated from backend */}
                    <p className="empty-state">No conversations yet</p>
                </div>
            </div>

            <div className="sidebar-footer">
                <div className="user-menu">
                    <button
                        className="user-button"
                        onClick={() => setShowProfile(!showProfile)}
                    >
                        {/* avatar shows first letter of user's name */}
                        <div className="user-avatar">
                            {user?.name?.charAt(0).toUpperCase()}
                        </div>
                        <span className="user-name">{user?.name}</span>
                    </button>

                    {/* dropdown menu toggles on user button click */}
                    {showProfile && (
                        <div className="user-dropdown">
                            <div className="user-info">
                                <p className="user-email">{user?.email}</p>
                            </div>
                            <button onClick={handleLogout} className="logout-btn">
                                Log out
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default Sidebar;
