#!/usr/bin/env node
/**
 * Real compile-check for generated Remotion compositions.
 *
 * This is NOT a stub. It uses the TypeScript compiler API to:
 *   1. Parse the source and surface genuine syntax diagnostics
 *      (unterminated JSX, unexpected tokens, etc).
 *   2. Walk the JSX tree and flag any capitalized JSX tag that has no
 *      corresponding import / local declaration -- the single most common
 *      mistake an LLM makes when writing Remotion code (using <Sequence>
 *      without importing it, etc).
 *
 * We deliberately do NOT attempt full module resolution against a real
 * Remotion install (--noResolve-equivalent): the goal of this node in the
 * pipeline is to catch and fix *generation* mistakes cheaply and fast,
 * before paying for an actual `npx remotion render` invocation, which is
 * what the Renderer node does downstream.
 *
 * Usage: node compiler_check.js <path-to-tsx-file>
 * Prints a single JSON object to stdout: {success, errors: [...]}
 */

const fs = require("fs");
const path = require("path");
let ts;
try {
  ts = require("../remotion/node_modules/typescript");
} catch (e) {
  ts = require("typescript");
}

const KNOWN_GLOBALS = new Set(["React", "Fragment"]);

function checkFile(filePath) {
  const source = fs.readFileSync(filePath, "utf8");
  const sourceFile = ts.createSourceFile(
    path.basename(filePath),
    source,
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX
  );

  const errors = [];

  // 1. Syntax diagnostics straight from the parser.
  // @ts-ignore -- internal field but stable across TS versions we care about
  const parseDiagnostics = sourceFile.parseDiagnostics || [];
  for (const diag of parseDiagnostics) {
    const { line } = sourceFile.getLineAndCharacterOfPosition(diag.start || 0);
    errors.push({
      message: ts.flattenDiagnosticMessageText(diag.messageText, "\n"),
      file: path.basename(filePath),
      line: line + 1,
      snippet: source.split("\n")[line] || null,
    });
  }

  // 2. Collect imported / declared identifiers.
  const importedNames = new Set();
  function collectImports(node) {
    if (ts.isImportDeclaration(node) && node.importClause) {
      const clause = node.importClause;
      if (clause.name) importedNames.add(clause.name.text);
      if (clause.namedBindings && ts.isNamedImports(clause.namedBindings)) {
        for (const el of clause.namedBindings.elements) {
          importedNames.add(el.name.text);
        }
      }
    }
    if (ts.isVariableStatement(node)) {
      for (const decl of node.declarationList.declarations) {
        if (ts.isIdentifier(decl.name)) importedNames.add(decl.name.text);
      }
    }
    ts.forEachChild(node, collectImports);
  }
  collectImports(sourceFile);

  // 3. Walk JSX tags, flag capitalized tags with no matching import/decl.
  function tagNameOf(tagNameNode) {
    return tagNameNode.getText ? tagNameNode.getText(sourceFile) : tagNameNode.escapedText;
  }

  function walkJsx(node) {
    let tagNameNode = null;
    if (ts.isJsxOpeningElement(node) || ts.isJsxSelfClosingElement(node)) {
      tagNameNode = node.tagName;
    }
    if (tagNameNode) {
      const name = tagNameOf(tagNameNode).split(".")[0]; // handle Foo.Bar usage
      const isCapitalized = /^[A-Z]/.test(name);
      if (isCapitalized && !importedNames.has(name) && !KNOWN_GLOBALS.has(name)) {
        const { line } = sourceFile.getLineAndCharacterOfPosition(node.getStart(sourceFile));
        errors.push({
          message: `'${name}' is used as a JSX component but is not imported or declared anywhere in this file.`,
          file: path.basename(filePath),
          line: line + 1,
          snippet: source.split("\n")[line] || null,
        });
      }
    }
    ts.forEachChild(node, walkJsx);
  }
  walkJsx(sourceFile);

  return { success: errors.length === 0, errors };
}

const target = process.argv[2];
if (!target) {
  console.error("Usage: node compiler_check.js <file.tsx>");
  process.exit(2);
}
const result = checkFile(target);
process.stdout.write(JSON.stringify(result));
