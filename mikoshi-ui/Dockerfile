FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
# In case package-lock doesn't exist yet, we just install based on package.json
RUN npm install
COPY . .
RUN npm run build
RUN npm prune --production

FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/build build/
COPY --from=builder /app/node_modules node_modules/
COPY package.json .
EXPOSE 3000
ENV NODE_ENV=production
ENV BODY_SIZE_LIMIT=100000000
CMD [ "node", "build" ]
