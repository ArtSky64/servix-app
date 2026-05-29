import { createRouter, createWebHistory } from 'vue-router';
import UserView from './views/UserView.vue';
import OperatorView from './views/OperatorView.vue';

const routes = [
  { path: '/user', component: UserView },
  { path: '/operator', component: OperatorView },
  { path: '/', redirect: '/user' } 
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;