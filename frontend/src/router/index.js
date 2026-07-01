import { createRouter, createWebHistory } from "vue-router"

const routes = [
  { path: "/", redirect: "/dashboard" },
  {
    path: "/dashboard",
    name: "Dashboard",
    component: () => import("../views/Dashboard.vue"),
    meta: { title: "数据看板" },
  },
  {
    path: "/query",
    name: "Query",
    component: () => import("../views/Query.vue"),
    meta: { title: "智能问数" },
  },
  {
    path: "/data",
    name: "DataManage",
    component: () => import("../views/DataManage.vue"),
    meta: { title: "数据管理" },
  },
]

const router = createRouter({ history: createWebHistory(), routes })
export default router
