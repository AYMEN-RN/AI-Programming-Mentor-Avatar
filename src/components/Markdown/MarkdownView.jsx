import React from 'react';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import 'highlight.js/styles/atom-one-dark.css';
import './MarkdownView.css';

/**
 * Safe Markdown renderer with GFM tables/lists and syntax-highlighted code blocks.
 */
const MarkdownView = ({ children }) => {
  const content = typeof children === 'string' ? children : '';

  if (!content.trim()) {
    return <div className="markdown-body" />;
  }

  return (
    <div className="markdown-body">
      <Markdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[[rehypeHighlight, { detect: true, ignoreMissing: true }]]}
        skipHtml
        components={{
          a: ({ node, ...props }) => (
            <a {...props} target="_blank" rel="noopener noreferrer" />
          ),
        }}
      >
        {content}
      </Markdown>
    </div>
  );
};

export default MarkdownView;
