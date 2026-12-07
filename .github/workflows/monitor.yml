name: 监控全能的野人发帖

on:
  schedule:
    - cron: '2,12,22,32,42,52 * * * *'
  workflow_dispatch:

concurrency:
  group: monitor-yeren
  cancel-in-progress: false

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0 # 获取完整历史，有助于解决冲突

      - name: 设置 Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: 安装依赖
        run: pip install requests

      - name: 运行监控
        env:
          WECOM_WEBHOOK: ${{ secrets.WECOM_WEBHOOK }}
        run: python monitor.py

      - name: 提交已推送记录
        # 去掉了 continue-on-error，如果 push 失败这里会红，方便你察觉
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"

          # 如果文件没有变化，直接结束
          if git diff --quiet seen_posts.json; then
            echo "没有变更，跳过提交"
            exit 0
          fi

          git add seen_posts.json
          git commit -m "update seen posts [skip ci]"
          
          # 核心修改：最多重试 3 次推送
          for i in {1..3}; do
            # 强行以远端为主，把远端的更新同步到本地 (解决被网页修改导致的冲突)
            git fetch origin main
            git rebase origin/main || (git rebase --abort && git reset --hard origin/main && exit 1)
            
            if git push origin main; then
              echo "✅ 成功推送到 GitHub"
              break
            else
              echo "⚠️ 推送失败，等待 3 秒后重试..."
              sleep 3
            fi
          done
