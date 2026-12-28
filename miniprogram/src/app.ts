import { PropsWithChildren } from 'react'
import Taro, { useLaunch } from '@tarojs/taro'

import './app.scss'

function App({ children }: PropsWithChildren<any>) {
  useLaunch(() => {
    // H5 下原生 tabBar 为 fixed 浮层（高 50px），用 CSS 变量让 tab 页内容避让
    if (Taro.getEnv() === Taro.ENV_TYPE.WEB && typeof document !== 'undefined') {
      document.body.classList.add('env-web')
    }
  })

  // children 是将要会渲染的页面
  return children
}
  


export default App
