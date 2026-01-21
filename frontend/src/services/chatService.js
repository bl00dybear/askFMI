import api from './api';

const chatService = {
    async getChatHistory() {
        const response = await api.get('/chat/history');
        return response.data;
    },
};

export default chatService;
