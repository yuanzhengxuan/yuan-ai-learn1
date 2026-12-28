import { Button, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import './index.scss'

/** D1 占位：生成中页（D3 接入真实出题接口与完整状态） */
export default function Generating() {
  return (
    <View className="gen-page">
      <View className="gen-body">
        <Text className="sfx sfx--blue">翻书中…</Text>
        <Text className="h1 gen-title">翻书出题中…</Text>
        <Text className="small muted">已等待 3 秒 · 通常 5–20 秒</Text>
        <View className="mt-auto gen-foot">
          <Button className="btn btn--block" onClick={() => Taro.navigateBack()}>
            取消并返回
          </Button>
        </View>
      </View>
    </View>
  )
}
