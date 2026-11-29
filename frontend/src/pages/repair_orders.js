        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "探头串线停判与试敲销单",
  "module": "秤架检修单",
  "caption": "秤架检修单",
  "detail": "三路基线成比例分不出路数时停判开单；复核员逐路试敲确认各路可单独响应、圈出串线窗后销单。试敲窗与串线窗均不进基线，停判后旧分析号失效。",
  "path": "/repair_orders",
  "columns": [
    {
      "name": "code",
      "label": "检修单号"
    },
    {
      "name": "gauge",
      "label": "秤架"
    },
    {
      "name": "reason",
      "label": "停判原因"
    },
    {
      "name": "state",
      "label": "单据状态"
    },
    {
      "name": "cross_windows",
      "label": "串线窗"
    },
    {
      "name": "tap_windows",
      "label": "试敲窗"
    },
    {
      "name": "opened_by",
      "label": "开单人"
    },
    {
      "name": "closed_by",
      "label": "销单人"
    }
  ],
  "layout": "stack",
  "view": "table",
  "actions": [
    {
      "name": "open_order",
      "label": "停判并开检修单",
      "path": "/repair_orders/open-order",
      "fields": [
        {
          "name": "code",
          "label": "检修单号",
          "kind": "text",
          "initial": "RO-24"
        },
        {
          "name": "gauge",
          "label": "秤架",
          "kind": "text",
          "initial": "G-SCI"
        },
        {
          "name": "reason",
          "label": "停判原因",
          "kind": "text",
          "initial": "探头串线三路成比例"
        },
        {
          "name": "cross_windows",
          "label": "串线窗号（JSON 数组）",
          "kind": "json",
          "initial": [
            "W-PULSE"
          ]
        }
      ],
      "help": "停判与检修单同事务生效；串线窗被圈出后不进基线，停判代次自增使旧分析号失效。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "close_order",
      "label": "逐路试敲后销单",
      "path": "/repair_orders/close-order",
      "fields": [
        {
          "name": "code",
          "label": "检修单号",
          "kind": "text",
          "initial": "RO-24"
        },
        {
          "name": "taps",
          "label": "三次试敲（JSON，每次含 code 与三路 probes）",
          "kind": "json",
          "initial": [
            {"code": "T-1", "probes": [5, 0.1, 0.2]},
            {"code": "T-2", "probes": [0.1, 5, 0.2]},
            {"code": "T-3", "probes": [0.1, 0.2, 5]}
          ]
        }
      ],
      "help": "三次试敲须各自主导一路且响应矩阵满秩，确认三路可单独响应后方可销单解除停判。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "repair_orders";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
