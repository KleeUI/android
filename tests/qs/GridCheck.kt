// Copyright 2026 The KleeUI Project
// SPDX-License-Identifier: Apache-2.0

package com.android.systemui.qs.panels.ui.compose.infinitegrid

private fun rows(widths: List<Int>, columns: Int): List<List<Int>> {
    val result = mutableListOf<MutableList<Int>>()
    for (w in widths) {
        check(w in 1..columns)
        if (result.isEmpty() || result.last().sum() + w > columns) {
            result.add(mutableListOf())
        }
        result.last().add(w)
    }
    return result
}

fun main() {
    val cupid = List(6) { 2 } + List(7) { 1 }
    val (tracks, newWidths) = balanceKleeLastRow(cupid, 4)
    check(tracks == 12)
    check(rows(newWidths, tracks).map { it.size } == listOf(2, 2, 2, 4, 3))
    check(newWidths.takeLast(3) == listOf(4, 4, 4))
    var cases = 0
    fun checkGrid(widths: List<Int>, cols: Int) {
        val original = rows(widths, cols)
        val (columns, balanced) = balanceKleeLastRow(widths, cols)
        val actual = rows(balanced, columns)
        check(original.map { it.size } == actual.map { it.size })
        val tail = original.lastOrNull().orEmpty()
        if (cols != 4 || tail.size !in 2..3 || tail.any { it != 1 }) {
            check(columns == cols && balanced == widths)
        } else {
            check(actual.last().distinct().size == 1 && actual.last().sum() == columns)
            for (i in 0 until widths.size - tail.size) {
                check(balanced[i] * cols == widths[i] * columns)
            }
        }
        cases++
    }
    fun generate(widths: List<Int>) {
        checkGrid(widths, 4)
        checkGrid(widths, 8)
        if (widths.size < 9) {
            for (span in listOf(1, 2, 4)) generate(widths + span)
        }
    }
    generate(emptyList())
    println("Passed $cases grid cases and the 13-tile cupid layout")
}
