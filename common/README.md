# common: what every bank includes

`ipc.6502`: the inter-bank area at the top of every bank (the same bytes in each): the thunks by which one bank calls
another, the interrupt's gates and the shared variables. `espad.6502`: exact delays (cycle-counted pads).
