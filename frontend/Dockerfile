FROM node:24-bookworm-slim
WORKDIR /home/node/app
RUN chown node:node .
USER node
COPY --chown=node:node package*.json ./
RUN npm ci --no-fund --no-audit
COPY --chown=node:node index.html vite.config.js tsconfig.json ./
COPY --chown=node:node src ./src
RUN npm run typecheck && npm run build
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
