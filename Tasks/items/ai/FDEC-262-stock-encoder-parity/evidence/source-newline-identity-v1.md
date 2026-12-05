# Shim source byte identity

The WSL compiler read the Windows working-tree bytes of `shim.cpp`, SHA-256
`d254d02c6b480425eda0def9f2e397dce8f5866b0bcc2d1de11425d9bbf188e5`.
Git stores the same content with LF line endings, SHA-256
`c0c787adad9c0b687691ef899ec9bad9b696b541958f5805c08ca02b5487a3f8`.
A byte comparison after replacing CRLF with LF in the working-tree bytes
matched the published Git blob exactly. This clarifies the source SHA in
`stock-encoder-parity-v1.md`; neither the code nor test result changed.
