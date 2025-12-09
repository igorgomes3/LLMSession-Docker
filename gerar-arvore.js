const fs = require('fs');
const path = require('path');

// Pastas a serem ignoradas
const IGNORE_FOLDERS = ['.expo', 'node_modules', '.git'];

// Gerar a árvore de diretórios
function generateTree(dir, prefix = '', isLast = true) {
  let output = '';
  const basename = path.basename(dir);
  
  // Adiciona o item atual
  const connector = isLast ? '└── ' : '├── ';
  output += prefix + connector + basename + '\n';
  
  // Prepara o prefixo para os filhos
  const newPrefix = prefix + (isLast ? '    ' : '│   ');
  
  try {
    const items = fs.readdirSync(dir);
    
    // Filtra itens ignorados
    const filteredItems = items.filter(item => !IGNORE_FOLDERS.includes(item));
    
    filteredItems.forEach((item, index) => {
      const fullPath = path.join(dir, item);
      const isLastItem = index === filteredItems.length - 1;
      
      try {
        const stat = fs.statSync(fullPath);
        
        if (stat.isDirectory()) {
          // Recursivamente processa subdiretórios
          output += generateTree(fullPath, newPrefix, isLastItem);
        } else {
          // Adiciona arquivo
          const fileConnector = isLastItem ? '└── ' : '├── ';
          output += newPrefix + fileConnector + item + '\n';
        }
      } catch (err) {
        // Ignora erros de permissão
      }
    });
  } catch (err) {
    output += newPrefix + '(erro ao ler diretório)\n';
  }
  
  return output;
}

// Diretório atual
const currentDir = process.cwd();
const dirName = path.basename(currentDir);

// Gera a árvore
let treeOutput = dirName + '\n';
treeOutput += generateTree(currentDir, '', true).split('\n').slice(1).join('\n');

// Salva em arquivo
const outputFile = 'estrutura-projeto.txt';
fs.writeFileSync(outputFile, treeOutput, 'utf8');

console.log(`✅ Estrutura salva em: ${outputFile}`);
console.log(`📁 Pastas ignoradas: ${IGNORE_FOLDERS.join(', ')}`);