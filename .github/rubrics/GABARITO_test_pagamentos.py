import pytest
from app.pagamentos import (
    calcular_desconto,
    aplicar_juros_atraso,
    validar_metodo_pagamento,
    processar_reembolso
)

def test_calcular_desconto():
    # Arrange
    valor = 100
    percentual = 10
    
    # Act
    resultado = calcular_desconto(valor, percentual)
    
    # Assert
    assert resultado == 90

def test_aplicar_juros_atraso():
    # Arrange
    valor_pago = 100
    dias_atraso = 5
    dias_ok = 0
    
    # Act
    resultado_com_atraso = aplicar_juros_atraso(valor_pago, dias_atraso)
    resultado_sem_atraso = aplicar_juros_atraso(valor_pago, dias_ok)
    
    # Assert
    # Bug do Ciclo 01 corrigido: Juros simples de 1% ao dia -> 100 + (100 * 0.01 * 5) = 105.0
    assert resultado_com_atraso == 105.0
    assert resultado_sem_atraso == 100.0

def test_validar_metodo_pagamento():
    # Arrange
    metodo_aceito_1 = "pix"
    metodo_aceito_2 = "cartao"
    metodo_rejeitado = "cheque"
    
    # Act
    resultado_pix = validar_metodo_pagamento(metodo_aceito_1)
    resultado_cartao = validar_metodo_pagamento(metodo_aceito_2)
    resultado_rejeitado = validar_metodo_pagamento(metodo_rejeitado)
    
    # Assert
    assert resultado_pix is True
    assert resultado_cartao is True
    assert resultado_rejeitado is False

def test_processar_reembolso():
    # Arrange
    valor_pago = 100.0
    valor_reembolso_parcial = 50.0
    valor_reembolso_limite = 100.0  # Boundary Value (Fronteira Exata)
    valor_reembolso_invalido = 101.0
    
    # Act
    resultado_parcial = processar_reembolso(valor_pago, valor_reembolso_parcial)
    resultado_limite = processar_reembolso(valor_pago, valor_reembolso_limite)
    resultado_invalido = processar_reembolso(valor_pago, valor_reembolso_invalido)
    
    # Assert
    assert resultado_parcial == 50.0
    assert resultado_limite == 100.0
    assert resultado_invalido == -1.0
