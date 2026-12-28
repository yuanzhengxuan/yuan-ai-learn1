import { Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import Mascot from '../../components/Mascot'
import { iconUri } from '../../utils/iconUri'
import './index.scss'

const MENU = [
  { icon: 'record', title: '学习记录', sub: '历次闯关，按时间倒序', bg: 'var(--yellow-l)' },
  { icon: 'chart', title: '学习分析', sub: '正确率趋势 · 薄弱知识点 TOP5', bg: 'var(--green-l)' },
  { icon: 'erase', title: '错题本', sub: '答错自动收录，按主题查看', bg: 'var(--red-l)' }
]

export default function Mine() {
  const m1Toast = () => {
    Taro.showToast({ title: 'M1 功能，敬请期待', icon: 'none' })
  }

  return (
    <View className="mine-page">
      <View className="mine-body">
        <View className="row">
          <View className="avatar">
            <Mascot cast="dan" mood="idle" size="xs" />
          </View>
          <View className="row__main">
            <View className="row__t mine-user__t">微信用户</View>
            <View className="row__s">静默登录 · 无需注册</View>
          </View>
        </View>

        <View className="kpi">
          <View className="kpi__cell">
            <Text className="kpi__b">—</Text>
            <Text className="kpi__s">累计闯关</Text>
          </View>
          <View className="kpi__cell">
            <Text className="kpi__b">—</Text>
            <Text className="kpi__s">累计答题</Text>
          </View>
          <View className="kpi__cell">
            <Text className="kpi__b">—</Text>
            <Text className="kpi__s">总正确率</Text>
          </View>
        </View>
        <Text className="tiny muted center">学习统计与记录 · M1 开放</Text>

        <View className="stack stack--6">
          {MENU.map((m) => (
            <View key={m.title} className="row" onClick={m1Toast}>
              <View className="row__ic" style={{ background: m.bg }}>
                <View className="row__ic-img" style={{ backgroundImage: iconUri(m.icon) }} />
              </View>
              <View className="row__main">
                <View className="row__t">{m.title}</View>
                <View className="row__s">{m.sub}</View>
              </View>
              <View className="row__go" style={{ backgroundImage: iconUri('chevron', '#8A8376') }} />
            </View>
          ))}
        </View>
      </View>
    </View>
  )
}
