import { Button, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import './index.scss'

/** D3 占位：报告页（D4 接入 /quiz/{id}/report 与完整报告 UI） */
export default function Report() {
  return (
    <View className="report-page">
      <View className="report-body">
        <Text className="h1">报告生成中…</Text>
        <Text className="small muted">D4 接入报告接口</Text>
        <View className="mt-auto">
          <Button className="btn btn--block" onClick={() => Taro.redirectTo({ url: '/pages/index/index' })}>
            回到首页
          </Button>
        </View>
      </View>
    </View>
  )
}
