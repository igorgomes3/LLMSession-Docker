const fs = require("fs").promises;
const path = require("path");

async function exportAppCode() {
  // Caminho da pasta "app" relativa a este arquivo
  const appFolderPath = path.join(__dirname, "app");

  // Nome do arquivo de saída
  const outputFilePath = path.join(__dirname, "codigo_completo_app.txt");

  try {
    // Lê os itens da pasta app
    const items = await fs.readdir(appFolderPath);

    const partes = [];

    for (const item of items) {
      const fullPath = path.join(appFolderPath, item);
      const stat = await fs.lstat(fullPath);

      // Considera somente arquivos, ignora subpastas
      if (stat.isFile()) {
        const content = await fs.readFile(fullPath, "utf8");

        partes.push(
          `Código do arquivo ${item}\n\n` +
          content +
          `\n\n========================================\n\n`
        );
      }
    }

    const finalText = partes.join("");

    await fs.writeFile(outputFilePath, finalText, "utf8");

    console.log("Arquivo gerado em:", outputFilePath);
  } catch (error) {
    console.error("Erro ao exportar arquivos da pasta app:", error);
  }
}

exportAppCode();