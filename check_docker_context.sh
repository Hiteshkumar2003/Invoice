#!/bin/bash

echo "=== Checking Docker Build Context ==="
echo ""
echo "Files that will be INCLUDED in Docker build context:"
echo "-----------------------------------------------------"

# Create a temporary tar to see what docker would send
tar -czf /tmp/test_context.tar.gz \
  --exclude-from=.dockerignore \
  --exclude=.git \
  . 2>/dev/null

# List contents
tar -tzf /tmp/test_context.tar.gz | head -50

echo ""
echo "Total files in context:"
tar -tzf /tmp/test_context.tar.gz | wc -l

echo ""
echo "Context size:"
du -h /tmp/test_context.tar.gz

echo ""
echo "=== Checking if venv is excluded ==="
if tar -tzf /tmp/test_context.tar.gz | grep -q "venv/"; then
    echo "❌ ERROR: venv directory IS included in build context!"
    echo "Files from venv:"
    tar -tzf /tmp/test_context.tar.gz | grep "venv/" | head -20
else
    echo "✅ SUCCESS: venv directory is properly excluded"
fi

# Cleanup
rm /tmp/test_context.tar.gz

echo ""
echo "=== Current .dockerignore patterns ==="
cat .dockerignore
