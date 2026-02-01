---
name: fetch-notion-db
description: Fetch all records from Notion database
trigger: /fetch-notion-db
---

# Fetch Notion Database Records

IMPORTANT: This skill fetches all records from a specific Notion database.

## Steps

1. Use the `mcp__notion__notion-fetch` tool with the database ID: `2e5267a71e9b8011907dec75bfafdf63`
   - This will return the database schema and view URLs
   - Extract the view URL from the response (look for URLs in the format `https://www.notion.so/...?v=...`)

2. Use the `mcp__notion__notion-query-database-view` tool with the view URL obtained in step 1
   - This will return all records matching that view's filters and settings

3. Display the results to the user in a readable format

## Example

When the user types `/fetch-notion-db`, you should:
1. Fetch the database structure
2. Query the database view to get all records
3. Present the data in a clear, formatted way
