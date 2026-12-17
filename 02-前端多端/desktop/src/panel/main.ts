import { createApp } from 'vue';
import PanelApp from './PanelApp.vue';
import { initTheme } from '@shared/theme';
import '@shared/styles/tokens.css';
import '@shared/styles/chat.css';
import './panel.css';

initTheme();
createApp(PanelApp).mount('#panel');
